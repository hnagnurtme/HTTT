import io
import frappe
import qrcode
import qrcode.image.svg


@frappe.whitelist()
def get_qr_svg(asset: str) -> str:
    """Generate an inline SVG QR code pointing to /app/asset/<asset>."""
    if not asset or not frappe.db.exists("Asset", asset):
        frappe.throw(f"Không tìm thấy tài sản: {asset}")

    if not frappe.has_permission("Asset", "read", asset):
        frappe.throw("Không có quyền xem tài sản này.", frappe.PermissionError)

    url = frappe.utils.get_url(f"/app/asset/{asset}")
    factory = qrcode.image.svg.SvgPathImage
    img = qrcode.make(url, image_factory=factory)
    buf = io.BytesIO()
    img.save(buf)
    return buf.getvalue().decode("utf-8")
