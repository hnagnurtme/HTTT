"""Layer 4 Deterministic Post-Verifier & Grounded Structured Card Builder (Zero Hallucination)."""

import json
import re

CITE_TAG_RE = re.compile(r"\[E(\d+)\]")
RECORD_ID_RE = re.compile(r"\b(?:THUA-\d{3,6}|(?:HD|DG|VP|TH|NT|TL|SC)-\d{4}-\d{3,6})\b", re.IGNORECASE)
NUMBER_RE = re.compile(r"(?<![A-Za-z0-9/\-])\d[\d.,]*\d|\b\d{4,}\b")

# Years & Vietnamese statutory references excluded from numerical hallucination audit
STATUTE_TOKENS = {"2014", "2024", "2025", "2026", "2027", "1000", "10000"}


def _collect_evidence_numbers(evidence_blocks: list[dict]) -> set[str]:
    blob = json.dumps(evidence_blocks, ensure_ascii=False, default=str)
    nums: set[str] = set()
    for raw in NUMBER_RE.findall(blob):
        digits = re.sub(r"[.,]", "", raw)
        if digits:
            nums.add(digits)
            try:
                val = float(raw.replace(",", "")) if "." in raw and "," not in raw else float(digits)
                nums.add(str(int(round(val))))
                nums.add(str(round(val / 1_000_000.0, 2)))
                nums.add(str(round(val / 1_000_000_000.0, 2)))
            except ValueError:
                pass

    # Accumulate exact sums of matching numeric fields across multiple evidence blocks
    # (e.g. combining Leased + Vacant parcel totals across E1 and E2).
    if len(evidence_blocks) > 1:
        field_sums: dict[str, float] = {}
        field_counts: dict[str, int] = {}
        for block in evidence_blocks:
            data = block.get("data")
            if not isinstance(data, dict):
                continue
            for k, v in data.items():
                if isinstance(v, bool) or not isinstance(v, (int, float)):
                    continue
                field_sums[k] = field_sums.get(k, 0.0) + float(v)
                field_counts[k] = field_counts.get(k, 0) + 1
        for k, total in field_sums.items():
            if field_counts.get(k, 0) > 1:
                nums.add(str(int(round(total))))
                nums.add(str(round(total, 2)))
                nums.add(str(round(total / 1_000_000.0, 2)))

    return nums


def verify_grounded_answer(
    answer_markdown: str,
    used_evidence_ids: list[str],
    evidence_blocks: list[dict],
) -> tuple[bool, str]:
    """Verify every citation tag, PAAMS record code, and significant figure against evidence_blocks."""
    text = (answer_markdown or "").strip()
    if not text:
        return False, "Empty answer_markdown"

    valid_ids = {b["evidence_id"] for b in evidence_blocks}
    if not used_evidence_ids:
        return False, "Missing used_evidence_ids"
    for eid in used_evidence_ids:
        if eid not in valid_ids:
            return False, f"Fabricated evidence ID: {eid}"

    cited_in_text = [f"E{m}" for m in CITE_TAG_RE.findall(text)]
    if not cited_in_text:
        return False, "Answer lacks [En] inline citations"
    for eid in cited_in_text:
        if eid not in valid_ids:
            return False, f"Text cites non-existent evidence [{eid}]"

    evidence_blob_upper = json.dumps(evidence_blocks, ensure_ascii=False, default=str).upper()
    for rec_id in RECORD_ID_RE.findall(text):
        if rec_id.upper() not in evidence_blob_upper:
            return False, f"Fabricated record code: {rec_id}"

    # Strip bracketed tokens & statute citations like 73/2026, 31/2024, [E1], [PII_1] before auditing numbers
    scrubbed = re.sub(r"\[(?:E|PII|CCCD|PHONE)_?\d+\]", " ", text)
    scrubbed = re.sub(r"\b\d{1,4}/\d{4}\b", " ", scrubbed)
    scrubbed = re.sub(r"\b\d{4}-\d{2}-\d{2}\b", " ", scrubbed)
    scrubbed = re.sub(r"\b\d{2}/\d{2}/\d{4}\b", " ", scrubbed)

    ev_nums = _collect_evidence_numbers(evidence_blocks)
    for raw in NUMBER_RE.findall(scrubbed):
        digits = re.sub(r"[.,]", "", raw)
        trimmed_digits = re.sub(r"[.,]", "", re.sub(r"[.,]0{1,2}$", "", raw))
        if len(digits) < 4 or digits in STATUTE_TOKENS:
            continue
        # Handle Vietnamese "triệu" or plain formatted integer (including trailing .0 / ,0 / .00)
        if digits in ev_nums or trimmed_digits in ev_nums:
            continue
        # Accept scaled representation (e.g. 10.300.000 -> 10,3 triệu)
        if raw.replace(",", ".") in ev_nums:
            continue
        return False, f"Unverified number in LLM output: {raw}"

    return True, ""


def build_structured_cards(evidence_blocks: list[dict]) -> list[dict]:
    cards = []
    for b in evidence_blocks:
        cards.append(
            {
                "evidence_id": b["evidence_id"],
                "title": b.get("title") or b.get("name") or b["evidence_id"],
                "doctype": b.get("doctype") or "",
                "name": b.get("name") or "",
                "route": b.get("route") or "",
                "items": b.get("card_items") or [],
            }
        )
    return cards


def build_citations(evidence_blocks: list[dict]) -> list[dict]:
    citations = []
    for b in evidence_blocks:
        data = b.get("data") or {}
        excerpt = ""
        if isinstance(data, dict) and data.get("noi_dung_trich"):
            excerpt = str(data["noi_dung_trich"])[:260]
        elif b.get("card_items"):
            excerpt = " · ".join(f"{it['label']}: {it['value']}" for it in b["card_items"][:3])
        citations.append(
            {
                "id": b["evidence_id"],
                "label": b.get("title") or b.get("name") or b["evidence_id"],
                "doctype": b.get("doctype") or "",
                "name": b.get("name") or "",
                "route": b.get("route") or "",
                "page": b.get("page"),
                "excerpt": excerpt,
            }
        )
    return citations


def build_deterministic_fallback_markdown(evidence_blocks: list[dict], notice: str | None = None) -> str:
    lines = []
    if notice:
        lines.append(f"*{notice}*\n")
    lines.append(f"Tìm thấy **{len(evidence_blocks)}** nguồn dữ liệu xác thực từ hệ thống PAAMS:")
    for b in evidence_blocks:
        eid = b["evidence_id"]
        title = b.get("title") or b.get("name")
        facts = b.get("card_items") or []
        summary_parts = [f"{it['label']}: **{it['value']}**" for it in facts[:5]]
        detail = " | ".join(summary_parts) if summary_parts else "Xem chi tiết ở thẻ dữ liệu bên dưới."
        lines.append(f"- **[{eid}] {title}**: {detail}")
    return "\n".join(lines)
