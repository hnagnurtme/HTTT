"""Standalone FastAPI AI Gateway for PAAMS (PII-masked digest, Dual-Mode Chat Plan/Synthesize, 429 Failover)."""

import json
import logging
import os
import re
import uuid
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

from providers import FailoverRouter, ProviderError
from schemas import (
    EmbedRequest,
    EmbedResponse,
    PlanRequest,
    PlanResponse,
    ProviderHealthResponse,
    SynthesizeRequest,
    SynthesizeResponse,
    ToolCallSpec,
)

logging.basicConfig(level=logging.INFO)
LOCAL_EVIDENCE_MAX_BLOCKS = int(os.getenv("PAAMS_LOCAL_EVIDENCE_MAX_BLOCKS", "4"))
LOCAL_EVIDENCE_MAX_CHARS = int(os.getenv("PAAMS_LOCAL_EVIDENCE_MAX_CHARS", "1500"))
logger = logging.getLogger("paams-ai-gateway")

app = FastAPI(title="PAAMS AI Gateway", version="2.0.0")
router = FailoverRouter()

CCCD_RE = re.compile(r"\b\d{12}\b")
PHONE_RE = re.compile(r"(?<![\w+])(?:\+84|0)(?:3|5|7|8|9)\d{8}(?!\d)")

PLAN_SCHEMA = {
    "type": "object",
    "properties": {
        "intent": {"type": "string"},
        "out_of_scope": {"type": "boolean"},
        "tool_calls": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "args_json": {"type": "string"},
                },
                "required": ["name", "args_json"],
            },
        },
    },
    "required": ["intent", "out_of_scope", "tool_calls"],
}

SYNTHESIZE_SCHEMA = {
    "type": "object",
    "properties": {
        "answer_markdown": {"type": "string"},
        "used_evidence_ids": {"type": "array", "items": {"type": "string"}},
        "cannot_answer": {"type": "boolean"},
    },
    "required": ["answer_markdown", "used_evidence_ids", "cannot_answer"],
}


class DigestRequest(BaseModel):
    model: str | None = None
    payload: dict


def _mask(text: str) -> str:
    text = CCCD_RE.sub("[CCCD]", text or "")
    text = PHONE_RE.sub("[PHONE]", text)
    return text


def _require_token(x_paams_token: str | None):
    expected = os.environ.get("PAAMS_GATEWAY_TOKEN", "").strip()
    if expected and x_paams_token != expected:
        raise HTTPException(status_code=401, detail="invalid token")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/v1/health/providers", response_model=ProviderHealthResponse)
def health_providers(
    deployment_mode: str | None = None,
    local_model: str | None = None,
    x_paams_token: str | None = Header(default=None),
):
    _require_token(x_paams_token)
    return router.get_health(requested_mode=deployment_mode, local_model=local_model)


@app.post("/v1/embed", response_model=EmbedResponse)
def create_embedding(req: EmbedRequest, x_paams_token: str | None = Header(default=None)):
    _require_token(x_paams_token)
    safe_text = _mask(req.text)
    try:
        vec, model_version = router.embed(
            safe_text,
            requested_mode=req.deployment_mode,
            embedding_provider=req.embedding_provider,
        )
        return EmbedResponse(embedding=vec, model_version=model_version, dim=len(vec))
    except ProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.post("/v1/chat/plan", response_model=PlanResponse)
def plan_tools(req: PlanRequest, x_paams_token: str | None = Header(default=None)):
    _require_token(x_paams_token)
    request_id = str(uuid.uuid4())
    masked_q = _mask(req.masked_question)
    allowed_names = {t.name for t in req.allowed_tools}
    logger.info("plan request_id=%s mode=%s masked_q=%s", request_id, req.deployment_mode, masked_q[:160])

    tools_desc = json.dumps([t.model_dump() for t in req.allowed_tools], ensure_ascii=False)
    system_prompt = (
        "Bạn là bộ điều phối truy vấn nội bộ cho hệ thống PAAMS (Quản lý đất công ích 5% & Tài sản công UBND xã/phường).\n"
        "NHIỆM VỤ: Dựa vào câu hỏi người dùng, chọn 1 đến 3 công cụ phù hợp nhất trong danh sách allowed_tools.\n"
        "QUY TẮC BẮT BUỘC:\n"
        "1. Chỉ được chọn tool nằm trong allowed_tools. Không tự bịa tên tool hoặc tham số không có trong schema.\n"
        "2. Nếu câu hỏi hoàn toàn ngoài phạm vi PAAMS (giá vàng, thời tiết, thơ ca, giải trí...), đặt out_of_scope=true và tool_calls=[].\n"
        "3. Nếu câu hỏi về quy định pháp luật, mức phạt, thời hạn, quy trình, dùng search_internal_knowledge.\n"
        "4. Với mỗi phần tử trong tool_calls, đặt args_json là chuỗi JSON hợp lệ chứa tham số (VD: '{\"location\": \"Thon 1\"}' hoặc '{}'). TUYỆT ĐỐI KHÔNG tự bịa mã hồ sơ (THUA-..., HD-..., DG-...) nếu không có trong câu hỏi hoặc ngữ cảnh.\n"
        "5. Trả về đúng JSON theo schema."
    )
    user_prompt = (
        f"Câu hỏi (đã che PII): {masked_q}\n"
        f"Thực thể nhận diện sẵn: {json.dumps(req.detected_entities, ensure_ascii=False)}\n"
        f"Ngữ cảnh gần đây: {json.dumps(req.history_summary[-4:], ensure_ascii=False)}\n"
        f"Danh sách allowed_tools: {tools_desc}"
    )

    try:
        raw, served_by, trace = router.run_json_chain(
            requested_mode=req.deployment_mode,
            local_model=req.local_model,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            schema=PLAN_SCHEMA,
        )
        valid_calls = []
        for tc in raw.get("tool_calls") or []:
            if not isinstance(tc, dict) or tc.get("name") not in allowed_names:
                continue
            parsed_args = tc.get("args")
            if not isinstance(parsed_args, dict):
                raw_args_str = tc.get("args_json")
                if isinstance(raw_args_str, str) and raw_args_str.strip():
                    try:
                        decoded = json.loads(raw_args_str)
                        parsed_args = decoded if isinstance(decoded, dict) else {}
                    except json.JSONDecodeError:
                        parsed_args = {}
                else:
                    parsed_args = {}
            valid_calls.append(ToolCallSpec(name=tc["name"], args=parsed_args))
        return PlanResponse(
            intent=str(raw.get("intent") or "INTERNAL_QUERY"),
            tool_calls=valid_calls[:3],
            out_of_scope=bool(raw.get("out_of_scope", False)),
            served_by_model=served_by,
            failover_trace=trace,
        )
    except ProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.post("/v1/chat/synthesize", response_model=SynthesizeResponse)
def synthesize_answer(req: SynthesizeRequest, x_paams_token: str | None = Header(default=None)):
    _require_token(x_paams_token)
    request_id = str(uuid.uuid4())
    masked_q = _mask(req.masked_question)
    logger.info(
        "synthesize request_id=%s mode=%s evidence_count=%d",
        request_id,
        req.deployment_mode,
        len(req.evidence_blocks),
    )

    if not req.evidence_blocks:
        return SynthesizeResponse(
            answer_markdown="Không có dữ liệu bằng chứng để trả lời.",
            used_evidence_ids=[],
            cannot_answer=True,
            served_by_model="guardrail",
            failover_trace=[],
        )

    evidence_payload = [_mask(json.dumps(b.model_dump(), ensure_ascii=False)) for b in req.evidence_blocks]
    if req.deployment_mode == "on_premise":
        # Model cục bộ nhỏ chạy chậm theo độ dài prompt: giữ vài khối đầu, cắt mỗi khối (backend vẫn kiểm số liệu trên bằng chứng đầy đủ)
        evidence_payload = [
            e if len(e) <= LOCAL_EVIDENCE_MAX_CHARS else e[:LOCAL_EVIDENCE_MAX_CHARS] + "…[đã cắt]"
            for e in evidence_payload[:LOCAL_EVIDENCE_MAX_BLOCKS]
        ]
    system_prompt = (
        "Bạn là Trợ lý PAAMS chuyên về Quản lý Đất công ích 5% & Tài sản công cấp Xã/Phường.\n"
        "QUY TẮC CHỐNG BỊA SỐ LIỆU (BẮT BUỘC 100%):\n"
        "1. CHỈ được trả lời dựa trên dữ liệu có trong danh sách evidence_blocks dưới đây.\n"
        "2. TUYỆT ĐỐI KHÔNG suy đoán, ước lượng hoặc tự thêm mã hồ sơ, tên người, diện tích hay số tiền không có trong evidence_blocks.\n"
        "3. Mọi khẳng định quan trọng BẮT BUỘC gắn thẻ trích dẫn đúng dạng [E1], [E2]... và liệt kê ID đã dùng vào used_evidence_ids.\n"
        "4. Giữ nguyên các token [PII_x], [CCCD_x], [PHONE_x] đúng nguyên văn, KHÔNG sửa đổi token.\n"
        "5. Nếu evidence_blocks không đủ để trả lời câu hỏi, đặt cannot_answer=true.\n"
        "6. Trình bày ngắn gọn, rõ ràng bằng tiếng Việt dạng Markdown (gạch đầu dòng rõ số liệu), tối đa khoảng 150 từ. Trả về đúng JSON schema."
    )
    user_prompt = (
        f"Câu hỏi: {masked_q}\n"
        f"Bằng chứng evidence_blocks:\n" + "\n".join(evidence_payload)
    )

    try:
        raw, served_by, trace = router.run_json_chain(
            requested_mode=req.deployment_mode,
            local_model=req.local_model,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            schema=SYNTHESIZE_SCHEMA,
        )
        return SynthesizeResponse(
            answer_markdown=str(raw.get("answer_markdown") or "").strip(),
            used_evidence_ids=[str(x) for x in (raw.get("used_evidence_ids") or [])],
            cannot_answer=bool(raw.get("cannot_answer", False)),
            served_by_model=served_by,
            failover_trace=trace,
        )
    except ProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.post("/v1/digest")
def create_digest(req: DigestRequest, x_paams_token: str | None = Header(default=None)):
    _require_token(x_paams_token)
    request_id = str(uuid.uuid4())
    tasks = req.payload.get("tasks") or []
    sanitized_tasks = [
        {
            "id": t.get("id"),
            "level": t.get("level"),
            "type": t.get("type"),
            "due_date": t.get("due_date"),
            "notes": _mask(str(t.get("notes") or "")),
        }
        for t in tasks
    ]
    # DoD-7: Only masked payloads are logged or forwarded outside VPC
    logger.info("request_id=%s masked_tasks=%s", request_id, sanitized_tasks)

    # Gợi ý theo mức độ; thứ tự đầu vào đã được backend xếp theo điểm ưu tiên
    advice = {
        "Qua_Han": "Xử lý ngay: liên hệ bên liên quan, lập phương án và cập nhật kết quả vào hồ sơ gốc.",
        "Tre_Han": "Xác nhận tiến độ thực tế, báo cáo lý do trễ và chốt hạn mới.",
        "Sap_Den_Han": "Chuẩn bị hồ sơ và phân công người phụ trách trước hạn.",
        "Khan_Cap": "Ưu tiên cao: phân công người phụ trách và hoàn tất trước hạn.",
        "Canh_Bao": "Theo dõi sát: rà soát hồ sơ và lên kế hoạch xử lý trong tuần.",
        "Thong_Bao": "Lưu ý: nắm tình trạng và xử lý theo kế hoạch thường kỳ.",
    }
    level_label = {"Qua_Han": "quá hạn", "Tre_Han": "trễ hạn", "Sap_Den_Han": "sắp đến hạn",
        "Khan_Cap": "khẩn cấp", "Canh_Bao": "cảnh báo", "Thong_Bao": "thông báo"}

    viec = []
    for t in sanitized_tasks:
        if not t.get("id"):
            continue
        lvl = str(t.get("level") or "")
        note = (t.get("notes") or "").strip()
        why = f"Việc {level_label.get(lvl, lvl or 'cần rà soát')}, hạn xử lý {t.get('due_date')}."
        if note:
            why += f" {note[:160]}"
        viec.append(
            {
                "id": t["id"],
                "vi_sao_gap": why,
                "nen_lam": advice.get(lvl, "Mở hồ sơ gốc và cập nhật kết quả rà soát trước hạn."),
            }
        )

    counts: dict[str, int] = {}
    for t in sanitized_tasks:
        counts[str(t.get("level") or "")] = counts.get(str(t.get("level") or ""), 0) + 1
    breakdown = ", ".join(f"{n} {level_label.get(k, k)}" for k, n in counts.items() if k)
    top = "".join(f"<li><strong>{v['id']}</strong>: {v['vi_sao_gap']}</li>" for v in viec[:5])
    tom_tat = (
        f"<p>Có <strong>{len(viec)}</strong> việc cần xử lý" + (f" ({breakdown})" if breakdown else "") + ".</p>"
        + (f"<p>5 việc ưu tiên nhất:</p><ul>{top}</ul>" if top else "")
    )
    return {"request_id": request_id, "tom_tat": tom_tat, "viec": viec}
