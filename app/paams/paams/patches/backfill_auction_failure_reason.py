import frappe


def execute():
    """Backfill ly_do_khong_thanh for existing failed auctions (before K.6 Đ.125 reason split)."""
    if not frappe.db.has_column("PAAMS Land Auction", "ly_do_khong_thanh"):
        return
    names = frappe.get_all(
        "PAAMS Land Auction",
        filters={"ket_qua_phien": "Khong_Thanh", "ly_do_khong_thanh": ["in", ["", None]]},
        pluck="name",
    )
    for name in names:
        registered = frappe.db.count(
            "PAAMS Auction Bidder",
            {"parent": name, "parenttype": "PAAMS Land Auction", "da_nop_dat_truoc": 1, "du_dieu_kien": 1},
        )
        reason = "Khong_Co_Nguoi_Hoac_1_Nguoi_DK" if registered < 2 else "Chi_1_Nguoi_Du_Hoac_Tra_Gia"
        frappe.db.set_value("PAAMS Land Auction", name, "ly_do_khong_thanh", reason, update_modified=False)
