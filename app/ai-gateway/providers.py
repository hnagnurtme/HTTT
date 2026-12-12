"""Dual-mode LLM providers, 429 Circuit Breaker, and FailoverRouter for PAAMS AI Gateway."""

import json
import logging
import os
import threading
import time
from typing import Any

import httpx

logger = logging.getLogger("paams-ai-gateway")


class ProviderError(Exception):
    pass


class ProviderRateLimitError(ProviderError):
    pass


class ProviderUnavailableError(ProviderError):
    pass


class CircuitBreaker:
    """Thread-safe per-model circuit breaker to skip rate-limited/down models in 0ms."""

    def __init__(self, threshold: int = 2, window_s: int = 60, cooldown_s: int = 90):
        self.threshold = max(1, threshold)
        self.window_s = max(5, window_s)
        self.cooldown_s = max(5, cooldown_s)
        self._lock = threading.Lock()
        self._failures: dict[str, list[float]] = {}
        self._open_until: dict[str, float] = {}

    def is_open(self, key: str) -> bool:
        now = time.monotonic()
        with self._lock:
            until = self._open_until.get(key, 0.0)
            if until > now:
                return True
            if key in self._open_until:
                del self._open_until[key]
            return False

    def cooldown_remaining(self, key: str) -> int:
        now = time.monotonic()
        with self._lock:
            until = self._open_until.get(key, 0.0)
            return max(0, int(round(until - now)))

    def record_failure(self, key: str):
        now = time.monotonic()
        with self._lock:
            hist = [ts for ts in self._failures.get(key, []) if (now - ts) <= self.window_s]
            hist.append(now)
            self._failures[key] = hist
            if len(hist) >= self.threshold:
                self._open_until[key] = now + self.cooldown_s
                self._failures[key] = []

    def record_success(self, key: str):
        with self._lock:
            self._failures.pop(key, None)
            self._open_until.pop(key, None)


def _extract_json_object(raw_text: str) -> dict[str, Any]:
    text = (raw_text or "").strip()
    if not text:
        raise ProviderError("Empty JSON response from LLM")
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end <= start:
            raise ProviderError(f"Malformed JSON: {text[:120]}")
        data = json.loads(text[start : end + 1])
    if not isinstance(data, dict):
        raise ProviderError("LLM JSON root must be an object")
    return data


def _strip_additional_props(schema: dict) -> dict:
    """Gemini responseSchema rejects 'additionalProperties'; normalize recursively."""
    if isinstance(schema, dict):
        return {
            k: _strip_additional_props(v)
            for k, v in schema.items()
            if k not in ("additionalProperties", "$schema", "title")
        }
    if isinstance(schema, list):
        return [_strip_additional_props(v) for v in schema]
    return schema


class BaseProvider:
    name: str = "base"

    def is_configured(self) -> bool:
        return False

    def generate_json(self, model: str, system_prompt: str, user_prompt: str, schema: dict, timeout_s: int) -> dict:
        raise NotImplementedError


class GeminiProvider(BaseProvider):
    name = "gemini"

    def __init__(self, api_key: str | None = None, use_vertex_express: bool | None = None):
        self.api_key = api_key if api_key is not None else os.environ.get("GEMINI_API_KEY", "").strip()
        if use_vertex_express is None:
            self.use_vertex_express = os.environ.get("GEMINI_USE_VERTEX_EXPRESS", "false").strip().lower() in (
                "1",
                "true",
                "yes",
            )
        else:
            self.use_vertex_express = bool(use_vertex_express)

    def is_configured(self) -> bool:
        return bool(self.api_key)

    def _is_vertex_express(self) -> bool:
        return self.use_vertex_express

    def _generate_url(self, model: str) -> str:
        if self._is_vertex_express():
            return f"https://aiplatform.googleapis.com/v1/publishers/google/models/{model}:generateContent"
        return f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

    def generate_json(self, model: str, system_prompt: str, user_prompt: str, schema: dict, timeout_s: int) -> dict:
        if not self.api_key:
            raise ProviderUnavailableError("GEMINI_API_KEY chưa được cấu hình")
        url = self._generate_url(model)
        headers = {"Content-Type": "application/json", "x-goog-api-key": self.api_key}
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "responseSchema": _strip_additional_props(schema),
            },
        }
        try:
            with httpx.Client(timeout=timeout_s) as client:
                resp = client.post(url, headers=headers, json=payload)
        except httpx.TimeoutException as exc:
            raise ProviderUnavailableError(f"Gemini timeout ({exc})") from exc
        except httpx.RequestError as exc:
            raise ProviderUnavailableError(f"Gemini network error ({exc})") from exc

        if resp.status_code == 429:
            raise ProviderRateLimitError("Gemini HTTP 429")
        if resp.status_code in (401, 403) or resp.status_code >= 500:
            raise ProviderUnavailableError(f"Gemini HTTP {resp.status_code}: {resp.text[:200]}")
        if resp.status_code >= 400:
            raise ProviderError(f"Gemini HTTP {resp.status_code}: {resp.text[:200]}")

        body = resp.json()
        candidates = body.get("candidates") or []
        parts = (((candidates[0] if candidates else {}).get("content") or {}).get("parts") or [])
        text = "".join(str(p.get("text") or "") for p in parts)
        return _extract_json_object(text)

    def embed(self, text: str, model: str = "gemini-embedding-001", dim: int = 1024, timeout_s: int = 8) -> list[float]:
        if not self.api_key:
            raise ProviderUnavailableError("GEMINI_API_KEY chưa được cấu hình")
        headers = {"Content-Type": "application/json", "x-goog-api-key": self.api_key}
        if self._is_vertex_express():
            url = f"https://aiplatform.googleapis.com/v1/publishers/google/models/{model}:predict"
            payload = {
                "instances": [{"content": text}],
                "parameters": {"outputDimensionality": dim},
            }
        else:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:embedContent"
            payload = {
                "model": f"models/{model}",
                "content": {"parts": [{"text": text}]},
                "outputDimensionality": dim,
            }
        try:
            with httpx.Client(timeout=timeout_s) as client:
                resp = client.post(url, headers=headers, json=payload)
        except (httpx.TimeoutException, httpx.RequestError) as exc:
            raise ProviderUnavailableError(f"Gemini embed error ({exc})") from exc

        if resp.status_code == 429:
            raise ProviderRateLimitError("Gemini embed HTTP 429")
        if resp.status_code >= 400:
            raise ProviderUnavailableError(f"Gemini embed HTTP {resp.status_code}: {resp.text[:200]}")
        body = resp.json()
        if self._is_vertex_express():
            preds = body.get("predictions") or []
            values = (((preds[0] if preds else {}).get("embeddings") or {}).get("values")) or []
        else:
            values = ((body.get("embedding") or {}).get("values")) or []
        if len(values) != dim:
            raise ProviderError(f"Unexpected embedding dim {len(values)} != {dim}")
        return [float(x) for x in values]


class OpenAICompatProvider(BaseProvider):
    """Covers Groq (https://api.groq.com/openai/v1) and OpenAI (https://api.openai.com/v1)."""

    def __init__(self, provider_name: str, base_url: str, api_key: str):
        self.name = provider_name
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key.strip()

    def is_configured(self) -> bool:
        return bool(self.api_key and self.base_url)

    def generate_json(self, model: str, system_prompt: str, user_prompt: str, schema: dict, timeout_s: int) -> dict:
        if not self.is_configured():
            raise ProviderUnavailableError(f"{self.name} chưa được cấu hình")
        url = f"{self.base_url}/chat/completions"
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        sys_with_schema = system_prompt
        if schema:
            sys_with_schema = (
                f"{system_prompt}\n\n"
                "BẮT BUỘC trả về duy nhất 1 JSON object hợp lệ khớp chính xác tên các trường trong schema sau:\n"
                f"{json.dumps(schema, ensure_ascii=False)}"
            )
        payload = {
            "model": model,
            "temperature": 0.0,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": sys_with_schema},
                {"role": "user", "content": user_prompt},
            ],
        }
        try:
            with httpx.Client(timeout=timeout_s) as client:
                resp = client.post(url, headers=headers, json=payload)
        except httpx.TimeoutException as exc:
            raise ProviderUnavailableError(f"{self.name} timeout ({exc})") from exc
        except httpx.RequestError as exc:
            raise ProviderUnavailableError(f"{self.name} network error ({exc})") from exc

        if resp.status_code == 429:
            raise ProviderRateLimitError(f"{self.name} HTTP 429")
        if resp.status_code in (401, 403) or resp.status_code >= 500:
            raise ProviderUnavailableError(f"{self.name} HTTP {resp.status_code}: {resp.text[:200]}")
        if resp.status_code >= 400:
            raise ProviderError(f"{self.name} HTTP {resp.status_code}: {resp.text[:200]}")

        choices = resp.json().get("choices") or []
        content = ((choices[0] if choices else {}).get("message") or {}).get("content") or ""
        return _extract_json_object(content)


class OllamaProvider(BaseProvider):
    name = "ollama"

    def __init__(self, base_url: str | None = None, keep_alive: str | None = None):
        self.base_url = (base_url or os.environ.get("OLLAMA_BASE_URL") or "http://host.docker.internal:11434").rstrip("/")
        self.keep_alive = keep_alive or os.environ.get("OLLAMA_KEEP_ALIVE") or "2m"

    def is_configured(self) -> bool:
        return bool(self.base_url)

    def is_reachable(self) -> bool:
        try:
            with httpx.Client(timeout=1.5) as client:
                resp = client.get(f"{self.base_url}/api/tags")
                return resp.status_code == 200
        except Exception:
            return False

    def generate_json(self, model: str, system_prompt: str, user_prompt: str, schema: dict, timeout_s: int) -> dict:
        url = f"{self.base_url}/api/chat"
        # think: false disables Qwen3 reasoning trace so output stays fast and matches JSON schema cleanly
        payload = {
            "model": model,
            "stream": False,
            "think": False,
            "keep_alive": self.keep_alive,
            "format": schema,
            "options": {"temperature": 0},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        try:
            with httpx.Client(timeout=max(timeout_s, 15)) as client:
                resp = client.post(url, json=payload)
        except httpx.TimeoutException as exc:
            raise ProviderUnavailableError(f"Ollama timeout ({exc})") from exc
        except httpx.RequestError as exc:
            raise ProviderUnavailableError(f"Ollama unreachable ({exc})") from exc

        if resp.status_code >= 400:
            raise ProviderUnavailableError(f"Ollama HTTP {resp.status_code}: {resp.text[:200]}")

        content = ((resp.json().get("message") or {}).get("content")) or ""
        return _extract_json_object(content)

    def embed(self, text: str, model: str = "bge-m3", dim: int = 1024, timeout_s: int = 10) -> list[float]:
        url = f"{self.base_url}/api/embed"
        try:
            with httpx.Client(timeout=timeout_s) as client:
                resp = client.post(url, json={"model": model, "input": text, "keep_alive": self.keep_alive})
        except (httpx.TimeoutException, httpx.RequestError) as exc:
            raise ProviderUnavailableError(f"Ollama embed unreachable ({exc})") from exc

        if resp.status_code >= 400:
            raise ProviderUnavailableError(f"Ollama embed HTTP {resp.status_code}")
        embs = resp.json().get("embeddings") or []
        vec = embs[0] if embs else []
        if len(vec) != dim:
            raise ProviderError(f"Unexpected Ollama embedding dim {len(vec)} != {dim}")
        return [float(x) for x in vec]


def _parse_chain(raw: str) -> list[tuple[str, str]]:
    items: list[tuple[str, str]] = []
    for part in (raw or "").split(","):
        part = part.strip()
        if not part or ":" not in part:
            continue
        prov, model = part.split(":", 1)
        items.append((prov.strip().lower(), model.strip()))
    return items


class FailoverRouter:
    """Routes requests across Cloud Hybrid (Gemini -> Flash-Lite -> Groq) or On-Premise Ollama."""

    def __init__(self):
        self.breaker = CircuitBreaker(
            threshold=int(os.environ.get("PAAMS_CIRCUIT_BREAKER_THRESHOLD", "2")),
            cooldown_s=int(os.environ.get("PAAMS_CIRCUIT_BREAKER_COOLDOWN_S", "90")),
        )
        self.step_timeout_s = int(os.environ.get("PAAMS_LLM_STEP_TIMEOUT_S", "15"))
        self.providers: dict[str, BaseProvider] = {
            "gemini": GeminiProvider(os.environ.get("GEMINI_API_KEY", "").strip()),
            "groq": OpenAICompatProvider(
                "groq",
                os.environ.get("GROQ_BASE_URL", "https://api.groq.com/openai/v1"),
                os.environ.get("GROQ_API_KEY", "").strip(),
            ),
            "openai": OpenAICompatProvider(
                "openai",
                os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1"),
                os.environ.get("OPENAI_API_KEY", "").strip(),
            ),
            "ollama": OllamaProvider(),
        }

    @property
    def lock_on_premise(self) -> bool:
        return os.environ.get("PAAMS_LOCK_ON_PREMISE", "false").strip().lower() in ("1", "true", "yes")

    def resolve_mode(self, requested_mode: str | None) -> str:
        if self.lock_on_premise:
            return "on_premise"
        default_mode = os.environ.get("PAAMS_DEPLOYMENT_MODE", "cloud_hybrid").strip().lower()
        mode = (requested_mode or default_mode or "cloud_hybrid").strip().lower()
        return "on_premise" if mode == "on_premise" else "cloud_hybrid"

    def _get_chain(self, mode: str, local_model: str | None = None) -> list[tuple[str, str]]:
        if mode == "on_premise":
            raw = os.environ.get("PAAMS_LOCAL_LLM_CHAIN", "ollama:qwen3:1.7b,ollama:qwen2.5:1.5b")
            chain = _parse_chain(raw)
            if local_model and local_model.strip():
                override = ("ollama", local_model.strip())
                chain = [override] + [c for c in chain if c != override]
            return chain
        raw = os.environ.get(
            "PAAMS_CLOUD_LLM_CHAIN",
            "gemini:gemini-3.6-flash,gemini:gemini-3.5-flash-lite,groq:openai/gpt-oss-120b,groq:openai/gpt-oss-20b",
        )
        return _parse_chain(raw)

    def run_json_chain(
        self,
        *,
        requested_mode: str | None,
        local_model: str | None,
        system_prompt: str,
        user_prompt: str,
        schema: dict,
    ) -> tuple[dict, str, list[str]]:
        mode = self.resolve_mode(requested_mode)
        chain = self._get_chain(mode, local_model=local_model)
        trace: list[str] = []

        for prov_name, model in chain:
            # Hard invariant: on_premise mode NEVER calls any external cloud provider
            if mode == "on_premise" and prov_name != "ollama":
                continue
            provider = self.providers.get(prov_name)
            if not provider or not provider.is_configured():
                trace.append(f"skip:{prov_name}:{model}:unconfigured")
                continue

            key = f"{prov_name}:{model}"
            if self.breaker.is_open(key):
                trace.append(f"skip:{key}:cooldown_{self.breaker.cooldown_remaining(key)}s")
                continue

            for attempt in range(2):
                try:
                    data = provider.generate_json(model, system_prompt, user_prompt, schema, self.step_timeout_s)
                    self.breaker.record_success(key)
                    trace.append(f"ok:{key}")
                    return data, key, trace
                except (ProviderRateLimitError, ProviderUnavailableError) as exc:
                    self.breaker.record_failure(key)
                    tag = "429" if isinstance(exc, ProviderRateLimitError) else "unavailable"
                    logger.warning("provider=%s model=%s attempt=%d failed: %s", prov_name, model, attempt + 1, exc)
                    trace.append(f"fail:{key}:{tag}")
                    if attempt == 0 and not self.breaker.is_open(key):
                        time.sleep(0.25)
                        continue
                    break
                except ProviderError as exc:
                    logger.warning("provider=%s model=%s attempt=%d failed: %s", prov_name, model, attempt + 1, exc)
                    trace.append(f"fail:{key}:schema_or_client")
                    break

        raise ProviderUnavailableError(f"All providers failed in mode={mode}: {trace}")

    @staticmethod
    def embedding_spec(mode: str) -> str:
        """Chọn nhà cung cấp embedding theo chế độ triển khai.

        Mặc định không đổi: PAAMS_EMBEDDING_PROVIDER (gemini:gemini-embedding-001). Chỉ khi đặt
        PAAMS_LOCAL_EMBEDDING_PROVIDER (ví dụ ollama:bge-m3) thì chế độ on_premise dùng mô hình cục bộ,
        dữ liệu không rời mạng nội bộ. Cột paams_chunk.embedding là vector(1024): bge-m3 dense cho 1024 chiều
        [CẦN KIỂM bằng lần gọi thật; provider tự từ chối nếu số chiều khác 1024]. Vector của hai mô hình khác
        nhau không so sánh được nên truy vấn lọc theo model_version và cần nạp lại kho khi đổi mô hình.
        """
        default = os.environ.get("PAAMS_EMBEDDING_PROVIDER", "gemini:gemini-embedding-001")
        local = os.environ.get("PAAMS_LOCAL_EMBEDDING_PROVIDER", "").strip()
        if mode == "on_premise" and local.startswith("ollama:"):
            return local
        return default

    def embed(self, text: str, requested_mode: str | None = None, embedding_provider: str | None = None) -> tuple[list[float], str]:
        mode = self.resolve_mode(requested_mode)
        spec = embedding_provider or self.embedding_spec(mode)
        if mode == "on_premise" and not spec.startswith("ollama:"):
            raise ProviderUnavailableError("Cloud embedding disabled in on_premise mode")

        prov_name, model = spec.split(":", 1) if ":" in spec else ("gemini", spec)
        prov_name = prov_name.strip().lower()
        model = model.strip()
        key = f"embed:{prov_name}:{model}"
        if self.breaker.is_open(key):
            raise ProviderRateLimitError(f"Embedding circuit open for {key}")

        try:
            if prov_name == "gemini":
                gem: GeminiProvider = self.providers["gemini"]  # type: ignore[assignment]
                vec = gem.embed(text, model=model, dim=1024, timeout_s=self.step_timeout_s)
                self.breaker.record_success(key)
                return vec, model
            if prov_name == "ollama":
                oll: OllamaProvider = self.providers["ollama"]  # type: ignore[assignment]
                vec = oll.embed(text, model=model, dim=1024, timeout_s=self.step_timeout_s)
                self.breaker.record_success(key)
                return vec, model
            raise ProviderUnavailableError(f"Unsupported embedding provider: {prov_name}")
        except (ProviderRateLimitError, ProviderUnavailableError):
            self.breaker.record_failure(key)
            raise

    def get_health(self, requested_mode: str | None = None, local_model: str | None = None) -> dict:
        mode = self.resolve_mode(requested_mode)
        chain = self._get_chain(mode, local_model=local_model)
        ollama: OllamaProvider = self.providers["ollama"]  # type: ignore[assignment]
        ollama_ok = ollama.is_reachable() if mode == "on_premise" else None

        tiers = []
        active_assigned = False
        for idx, (prov_name, model) in enumerate(chain, start=1):
            provider = self.providers.get(prov_name)
            key = f"{prov_name}:{model}"
            rem = self.breaker.cooldown_remaining(key)
            if not provider or not provider.is_configured():
                st = "UNCONFIGURED"
            elif rem > 0:
                st = "COOLDOWN"
            elif prov_name == "ollama" and ollama_ok is False:
                st = "OFFLINE"
            elif not active_assigned:
                st = "ACTIVE"
                active_assigned = True
            else:
                st = "STANDBY"
            tiers.append(
                {
                    "tier": idx,
                    "provider": prov_name,
                    "model": model,
                    "status": st,
                    "cooldown_remaining_s": rem,
                }
            )

        return {
            "deployment_mode": mode,
            "lock_on_premise": self.lock_on_premise,
            "embedding_provider": (
                "postgresql:tsvector_fts"
                if mode == "on_premise" and not self.embedding_spec(mode).startswith("ollama:")
                else self.embedding_spec(mode)
            ),
            "tiers": tiers,
        }
