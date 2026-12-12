"""Automated tests for Dual-Mode FailoverRouter, 429 Circuit Breaker, and On-Premise lock."""

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

GATEWAY_DIR = Path(__file__).resolve().parents[1]
if str(GATEWAY_DIR) not in sys.path:
    sys.path.insert(0, str(GATEWAY_DIR))

from providers import FailoverRouter, GeminiProvider, OpenAICompatProvider, ProviderRateLimitError  # noqa: E402


def _fresh_router(**env_overrides) -> FailoverRouter:
    defaults = {
        "GEMINI_API_KEY": "test-gem-key",
        "GROQ_API_KEY": "test-groq-key",
        "PAAMS_DEPLOYMENT_MODE": "cloud_hybrid",
        "PAAMS_LOCK_ON_PREMISE": "false",
        "PAAMS_CLOUD_LLM_CHAIN": "gemini:gemini-3.6-flash,gemini:gemini-3.5-flash-lite,groq:openai/gpt-oss-120b,groq:openai/gpt-oss-20b",
        "PAAMS_CIRCUIT_BREAKER_THRESHOLD": "2",
        "PAAMS_CIRCUIT_BREAKER_COOLDOWN_S": "90",
    }
    defaults.update(env_overrides)
    with patch.dict(os.environ, defaults, clear=False):
        return FailoverRouter()


class TestFailoverAndModes(unittest.TestCase):
    def test_ac17_gemini_429_fails_over_to_flash_lite_then_groq_and_trips_circuit_breaker(self):
        router = _fresh_router()
        calls: list[str] = []

        def fake_gemini(model, system_prompt, user_prompt, schema, timeout_s):
            calls.append(f"gemini:{model}")
            if model == "gemini-3.6-flash":
                raise ProviderRateLimitError("429")
            return {"answer_markdown": "Trả lời từ Flash-Lite [E1]", "used_evidence_ids": ["E1"], "cannot_answer": False}

        def fake_groq(model, system_prompt, user_prompt, schema, timeout_s):
            calls.append(f"groq:{model}")
            return {"answer_markdown": "Trả lời từ Groq [E1]", "used_evidence_ids": ["E1"], "cannot_answer": False}

        router.providers["gemini"].generate_json = fake_gemini
        router.providers["groq"].generate_json = fake_groq

        with patch("providers.time.sleep"):
            res1, served1, _ = router.run_json_chain(
                requested_mode="cloud_hybrid",
                local_model=None,
                system_prompt="sys",
                user_prompt="usr",
                schema={},
            )
        self.assertEqual(served1, "gemini:gemini-3.5-flash-lite")
        self.assertEqual(res1["used_evidence_ids"], ["E1"])
        self.assertTrue(router.breaker.is_open("gemini:gemini-3.6-flash"))

        calls.clear()

        def fake_gemini_both_429(model, system_prompt, user_prompt, schema, timeout_s):
            calls.append(f"gemini:{model}")
            raise ProviderRateLimitError("429")

        router.providers["gemini"].generate_json = fake_gemini_both_429
        with patch("providers.time.sleep"):
            _, served2, trace2 = router.run_json_chain(
                requested_mode="cloud_hybrid",
                local_model=None,
                system_prompt="sys",
                user_prompt="usr",
                schema={},
            )
        self.assertNotIn("gemini:gemini-3.6-flash", calls)
        self.assertEqual(served2, "groq:openai/gpt-oss-120b")
        self.assertTrue(any(t.startswith("skip:gemini:gemini-3.6-flash:cooldown_") for t in trace2))

    def test_ac19_on_premise_never_calls_cloud_and_lock_overrides_cloud_request(self):
        router = _fresh_router()
        called_cloud: list[str] = []
        called_ollama: list[str] = []

        def fail_if_cloud(*args, **kwargs):
            called_cloud.append("cloud_called")
            raise AssertionError("Cloud provider MUST NOT be called in on_premise mode!")

        def fake_ollama(model, system_prompt, user_prompt, schema, timeout_s):
            called_ollama.append(model)
            return {"answer_markdown": "Local OK [E1]", "used_evidence_ids": ["E1"], "cannot_answer": False}

        router.providers["gemini"].generate_json = fail_if_cloud
        router.providers["groq"].generate_json = fail_if_cloud
        router.providers["ollama"].generate_json = fake_ollama

        _, served, _ = router.run_json_chain(
            requested_mode="on_premise",
            local_model="qwen3:1.7b",
            system_prompt="sys",
            user_prompt="usr",
            schema={},
        )
        self.assertEqual(called_cloud, [])
        self.assertEqual(called_ollama, ["qwen3:1.7b"])
        self.assertEqual(served, "ollama:qwen3:1.7b")

        with patch.dict(os.environ, {"PAAMS_LOCK_ON_PREMISE": "true"}, clear=False):
            self.assertEqual(router.resolve_mode("cloud_hybrid"), "on_premise")
            _, served_locked, _ = router.run_json_chain(
                requested_mode="cloud_hybrid",
                local_model="qwen3:8b",
                system_prompt="sys",
                user_prompt="usr",
                schema={},
            )
            self.assertEqual(called_cloud, [])
            self.assertEqual(served_locked, "ollama:qwen3:8b")

    def test_gemini_provider_endpoint_autodetect_and_header_auth(self):
        captured: list[tuple[str, dict]] = []

        class _FakeResp:
            status_code = 200
            text = ""

            def json(self):
                return {
                    "candidates": [
                        {
                            "content": {
                                "parts": [
                                    {"text": '{"answer_markdown":"OK","used_evidence_ids":["E1"],"cannot_answer":false}'}
                                ]
                            }
                        }
                    ]
                }

        class _FakeClient:
            def __init__(self, *args, **kwargs):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def post(self, url, **kwargs):
                captured.append((url, kwargs))
                return _FakeResp()

        with patch("providers.httpx.Client", _FakeClient):
            aistudio_aq = GeminiProvider("AQ.test-aistudio-key")
            aistudio_aq.generate_json("gemini-3.6-flash", "sys", "usr", {"type": "object"}, 15)

            vertex_aq = GeminiProvider("AQ.test-vertex-key", use_vertex_express=True)
            vertex_aq.generate_json("gemini-3.6-flash", "sys", "usr", {"type": "object"}, 15)

        url1, kw1 = captured[0]
        self.assertEqual(url1, "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.6-flash:generateContent")
        self.assertEqual(kw1["headers"]["x-goog-api-key"], "AQ.test-aistudio-key")
        self.assertNotIn("params", kw1)
        self.assertNotIn("temperature", kw1["json"]["generationConfig"])

        url2, kw2 = captured[1]
        self.assertEqual(url2, "https://aiplatform.googleapis.com/v1/publishers/google/models/gemini-3.6-flash:generateContent")
        self.assertEqual(kw2["headers"]["x-goog-api-key"], "AQ.test-vertex-key")
        self.assertNotIn("params", kw2)

    def test_openai_compat_injects_schema_and_403_trips_breaker(self):
        groq_captured: list[dict] = []

        class _FakeGroqResp:
            status_code = 200
            text = ""

            def json(self):
                return {
                    "choices": [
                        {
                            "message": {
                                "content": '{"answer_markdown":"OK [E1]","used_evidence_ids":["E1"],"cannot_answer":false}'
                            }
                        }
                    ]
                }

        class _FakeGroqClient:
            def __init__(self, *args, **kwargs):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def post(self, url, **kwargs):
                groq_captured.append(kwargs["json"])
                return _FakeGroqResp()

        schema = {
            "type": "object",
            "properties": {"answer_markdown": {"type": "string"}, "used_evidence_ids": {"type": "array"}},
        }
        with patch("providers.httpx.Client", _FakeGroqClient):
            prov = OpenAICompatProvider("groq", "https://api.groq.com/openai/v1", "gsk_test")
            out = prov.generate_json("openai/gpt-oss-120b", "sys", "usr", schema, 15)

        self.assertEqual(out["used_evidence_ids"], ["E1"])
        sys_msg = groq_captured[0]["messages"][0]["content"]
        self.assertIn("answer_markdown", sys_msg)
        self.assertIn("used_evidence_ids", sys_msg)

        # HTTP 403 on Gemini should trip the circuit breaker after threshold=2 attempts
        router = _fresh_router()
        gemini_calls: list[str] = []

        class _Fake403Resp:
            status_code = 403
            text = "API disabled"

        class _FakeRouterClient:
            def __init__(self, *args, **kwargs):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def post(self, url, **kwargs):
                if "googleapis.com" in url:
                    gemini_calls.append(url)
                    return _Fake403Resp()
                groq_captured.append(kwargs["json"])
                return _FakeGroqResp()

        with patch("providers.httpx.Client", _FakeRouterClient), patch("providers.time.sleep"):
            _, served1, _ = router.run_json_chain(
                requested_mode="cloud_hybrid",
                local_model=None,
                system_prompt="sys",
                user_prompt="usr",
                schema=schema,
            )
            self.assertEqual(served1, "groq:openai/gpt-oss-120b")
            self.assertTrue(router.breaker.is_open("gemini:gemini-3.6-flash"))

            gemini_calls.clear()
            _, served2, trace2 = router.run_json_chain(
                requested_mode="cloud_hybrid",
                local_model=None,
                system_prompt="sys",
                user_prompt="usr",
                schema=schema,
            )
            self.assertEqual(gemini_calls, [])
            self.assertEqual(served2, "groq:openai/gpt-oss-120b")
            self.assertTrue(any(t.startswith("skip:gemini:gemini-3.6-flash:cooldown_") for t in trace2))

    def test_local_embedding_option_only_applies_when_configured_and_on_premise(self):
        # Mặc định (không đặt biến local): on_premise vẫn từ chối embedding cloud như cũ
        router = _fresh_router(PAAMS_LOCAL_EMBEDDING_PROVIDER="")
        with self.assertRaises(Exception) as ctx:
            router.embed("xin chào", requested_mode="on_premise")
        self.assertIn("Cloud embedding disabled", str(ctx.exception))

        # Đặt ollama:bge-m3: on_premise dùng Ollama cục bộ, cloud_hybrid vẫn dùng Gemini mặc định
        with patch.dict(os.environ, {"PAAMS_LOCAL_EMBEDDING_PROVIDER": "ollama:bge-m3"}, clear=False):
            router = _fresh_router(PAAMS_LOCAL_EMBEDDING_PROVIDER="ollama:bge-m3")
            self.assertEqual(router.embedding_spec("on_premise"), "ollama:bge-m3")
            self.assertEqual(router.embedding_spec("cloud_hybrid"), "gemini:gemini-embedding-001")
            seen = {}

            def fake_ollama_embed(text, model="bge-m3", dim=1024, timeout_s=10):
                seen["model"] = model
                seen["dim"] = dim
                return [0.0] * dim

            router.providers["ollama"].embed = fake_ollama_embed
            vec, version = router.embed("xin chào", requested_mode="on_premise")
            self.assertEqual((len(vec), version, seen["model"], seen["dim"]), (1024, "bge-m3", "bge-m3", 1024))
            self.assertEqual(router.get_health("on_premise")["embedding_provider"], "ollama:bge-m3")


if __name__ == "__main__":
    unittest.main()
