import io
from urllib.parse import quote

import frappe
import qrcode
import qrcode.image.svg


def asset_ui_path(asset: str, loai: str | None) -> str:
    """Hash route of the React PAAMS UI that opens this asset (D2.2.5).

    Công trình -> /#/infra, thiết bị -> /#/equipment; the list page reads ?search= on load.
    """
    route = "infra" if loai == "Cong_trinh" else "equipment"
    return f"/#/{route}?search={quote(asset, safe='')}"


def asset_ui_url(path: str) -> str:
    """Absolute URL for a React UI path.

    The React UI may be served on a different host than Frappe (dev: Vite on :5174),
    so the base is read from site config `paams_ui_url`, falling back to the Frappe site URL.
    """
    base = (frappe.conf.get("paams_ui_url") or frappe.utils.get_url()).rstrip("/")
    return base + path


@frappe.whitelist()
def get_qr_svg(asset: str) -> str:
    """Generate an inline SVG QR code pointing to the asset in the React PAAMS UI."""
    if not asset or not frappe.db.exists("Asset", asset):
        frappe.throw(f"Không tìm thấy tài sản: {asset}")

    if not frappe.has_permission("Asset", "read", asset):
        frappe.throw("Không có quyền xem tài sản này.", frappe.PermissionError)

    loai = frappe.db.get_value("Asset", asset, "paams_loai")
    url = asset_ui_url(asset_ui_path(asset, loai))
    factory = qrcode.image.svg.SvgPathImage
    img = qrcode.make(url, image_factory=factory)
    buf = io.BytesIO()
    img.save(buf)
    return buf.getvalue().decode("utf-8")
