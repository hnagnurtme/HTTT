import frappe


def execute():
    if not frappe.db.exists("DocType", "PAAMS Settings"):
        return
    frappe.db.set_single_value("PAAMS Settings", "ai_chat_enabled", 1)
    frappe.clear_document_cache("PAAMS Settings", "PAAMS Settings")
