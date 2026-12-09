"""Standalone FastAPI AI Gateway for PAAMS (PII masking & masked audit logging - DoD-7)."""

import logging
import os
import re
import uuid
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("paams-ai-gateway")

app = FastAPI(title="PAAMS AI Gateway", version="1.0.0")

CCCD_RE = re.compile(r"\b\d{12}\b")
PHONE_RE = re.compile(r"(?<![\w+])(?:\+84|0)(?:3|5|7|8|9)\d{8}(?!\d)")
GATEWAY_TOKEN = os.environ.get("PAAMS_GATEWAY_TOKEN", "")


class DigestRequest(BaseModel):
    model: str | None = None
    payload: dict


def _mask(text: str) -> str:
    text = CCCD_RE.sub("[CCCD]", text)
    text = PHONE_RE.sub("[PHONE]", text)
    return text


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/v1/digest")
def create_digest(req: DigestRequest, x_paams_token: str | None = Header(default=None)):
    if GATEWAY_TOKEN and x_paams_token != GATEWAY_TOKEN:
        raise HTTPException(status_code=401, detail="invalid token")
    request_id = str(uuid.uuid4())
    tasks = req.payload.get("tasks") or []
    sanitized_tasks = [
        {
            "id": t.get("id"),
            "level": t.get("level"),
            "due_date": t.get("due_date"),
            "notes": _mask(str(t.get("notes") or "")),
        }
        for t in tasks
    ]
    # DoD-7: Only masked payloads are logged or forwarded outside VPC
    logger.info("request_id=%s masked_tasks=%s", request_id, sanitized_tasks)

    viec = [
        {
            "id": t["id"],
            "vi_sao_gap": f"Mức độ {t['level']}, hạn xử lý {t['due_date']}.",
            "nen_lam": "Mở hồ sơ gốc và cập nhật kết quả rà soát trước hạn.",
        }
        for t in sanitized_tasks
        if t.get("id")
    ]
    tom_tat = f"<p>AI Gateway đã tổng hợp <strong>{len(viec)}</strong> việc ưu tiên cần xử lý.</p>"
    return {"request_id": request_id, "tom_tat": tom_tat, "viec": viec}
