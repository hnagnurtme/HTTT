import re

CCCD_PATTERN = re.compile(r"\b\d{12}\b")
PHONE_PATTERN = re.compile(r"(?<![\w+])(?:\+84|0)(?:3|5|7|8|9)\d{8}(?!\d)")


def mask_pii(text: str, extra_values: list[str] | None = None) -> tuple[str, dict[str, str]]:
    """Mask PII with reversible tokens: caller-supplied literals (names, addresses), 12-digit CCCD, VN phones."""
    token_map: dict[str, str] = {}
    masked = text or ""
    idx = 1

    def _replace_literal(val: str, prefix: str):
        nonlocal masked, idx
        clean = (val or "").strip()
        if not clean or len(clean) < 2:
            return
        if clean in masked:
            token = f"[{prefix}_{idx}]"
            idx += 1
            token_map[token] = clean
            masked = masked.replace(clean, token)

    for val in extra_values or []:
        _replace_literal(val, "PII")

    def _sub_pattern(pattern: re.Pattern, prefix: str):
        nonlocal masked, idx

        def _repl(match):
            nonlocal idx
            raw = match.group(0)
            token = f"[{prefix}_{idx}]"
            idx += 1
            token_map[token] = raw
            return token

        masked = pattern.sub(_repl, masked)

    _sub_pattern(CCCD_PATTERN, "CCCD")
    _sub_pattern(PHONE_PATTERN, "PHONE")
    return masked, token_map


def unmask_pii(text: str, token_map: dict[str, str]) -> str:
    restored = text or ""
    for token, original in token_map.items():
        restored = restored.replace(token, original)
    return restored
