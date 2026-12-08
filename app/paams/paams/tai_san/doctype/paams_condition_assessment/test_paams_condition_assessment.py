import frappe
from frappe.tests.utils import FrappeTestCase
from paams.tai_san.qr import get_qr_svg


class TestPAAMSTaiSan(FrappeTestCase):
    def test_qr_svg_generation_validation(self):
        with self.assertRaises(frappe.ValidationError):
            get_qr_svg("NON-EXISTENT-ASSET-XYZ")

        any_asset = frappe.db.get_value("Asset", {}, "name")
        if any_asset:
            svg = get_qr_svg(any_asset)
            self.assertIn("<svg", svg)
