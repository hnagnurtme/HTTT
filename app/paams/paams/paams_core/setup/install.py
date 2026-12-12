import json
import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
from frappe.permissions import add_permission, update_permission_property

PAAMS_ROLES = [
    ("PAAMS Land Officer", 1),
    ("PAAMS Asset Officer", 1),
    ("PAAMS Leader", 1),
    ("PAAMS Admin", 1),
    ("PAAMS AI", 0),
]

LOCATION_READ_ROLES = [
    "PAAMS Land Officer",
    "PAAMS Asset Officer",
    "PAAMS Leader",
    "PAAMS Admin",
    "PAAMS AI",
]


def after_install():
    ensure_roles_and_permissions()
    ensure_custom_fields()
    ensure_default_settings()
    ensure_default_legal_policies()
    ensure_workflows()
    ensure_audit_immutability_trigger()
    ensure_pgvector_chunk_table()
    ensure_paams_workspace()


def after_migrate():
    ensure_roles_and_permissions()
    ensure_custom_fields()
    ensure_default_settings()
    ensure_default_legal_policies()
    ensure_workflows()
    ensure_audit_immutability_trigger()
    ensure_pgvector_chunk_table()
    ensure_paams_workspace()


def ensure_roles_and_permissions():
    """Create PAAMS roles and baseline permissions on ERPNext/Frappe DocTypes."""
    for role_name, desk_access in PAAMS_ROLES:
        if not frappe.db.exists("Role", role_name):
            frappe.get_doc(
                {
                    "doctype": "Role",
                    "role_name": role_name,
                    "desk_access": desk_access,
                }
            ).insert(ignore_permissions=True)

    for role_name in LOCATION_READ_ROLES:
        add_permission("Location", role_name, 0)
        update_permission_property("Location", role_name, 0, "read", 1)

    add_permission("Location", "PAAMS Admin", 0)
    for p in ("read", "write", "create", "delete"):
        update_permission_property("Location", "PAAMS Admin", 0, p, 1)

    for dt in ("Asset", "Asset Maintenance", "Asset Maintenance Log", "Asset Movement"):
        if not frappe.db.exists("DocType", dt):
            continue
        add_permission(dt, "PAAMS Asset Officer", 0)
        for p in ("read", "write", "create", "submit"):
            update_permission_property(dt, "PAAMS Asset Officer", 0, p, 1)

        add_permission(dt, "PAAMS Leader", 0)
        for p in ("read", "write", "submit"):
            update_permission_property(dt, "PAAMS Leader", 0, p, 1)

        add_permission(dt, "PAAMS Admin", 0)
        for p in ("read", "write", "create", "submit", "cancel", "delete"):
            update_permission_property(dt, "PAAMS Admin", 0, p, 1)

        add_permission(dt, "PAAMS AI", 0)
        update_permission_property(dt, "PAAMS AI", 0, "read", 1)

    add_permission("Asset", "PAAMS Land Officer", 0)
    update_permission_property("Asset", "PAAMS Land Officer", 0, "read", 1)

    for master_dt in ("Company", "Item", "Asset Category", "Asset Maintenance Team", "Department", "User"):
        if not frappe.db.exists("DocType", master_dt):
            continue
        # User chứa email/SĐT toàn site: chỉ Lãnh đạo và Quản trị được đọc (nguyên tắc quyền tối thiểu)
        roles = ("PAAMS Leader", "PAAMS Admin") if master_dt == "User" else (
            "PAAMS Land Officer", "PAAMS Asset Officer", "PAAMS Leader", "PAAMS Admin"
        )
        for role_name in roles:
            add_permission(master_dt, role_name, 0)
            update_permission_property(master_dt, role_name, 0, "read", 1)


def ensure_custom_fields():
    """Create PAAMS Custom Fields on ERPNext Assets DocTypes (D2)."""
    custom_fields = {
        "Asset": [
            {
                "fieldname": "paams_section",
                "label": "Thông tin Tài sản công (PAAMS)",
                "fieldtype": "Section Break",
                "insert_after": "location",
            },
            {
                "fieldname": "paams_loai",
                "label": "Phân loại PAAMS",
                "fieldtype": "Select",
                "options": "Cong_trinh\nThiet_bi",
                "default": "Cong_trinh",
                "reqd": 1,
                "insert_after": "paams_section",
                "in_list_view": 1,
                "in_standard_filter": 1,
            },
            {
                "fieldname": "paams_loai_cong_trinh",
                "label": "Loại công trình",
                "fieldtype": "Select",
                "options": "\nNhà văn hóa\nTrạm y tế\nTrường học\nChợ / Công trình công cộng\nKhác",
                "depends_on": "eval:doc.paams_loai=='Cong_trinh'",
                "insert_after": "paams_loai",
                "allow_on_submit": 1,
            },
            {
                "fieldname": "paams_dia_chi",
                "label": "Địa chỉ công trình",
                "fieldtype": "Data",
                "depends_on": "eval:doc.paams_loai=='Cong_trinh'",
                "insert_after": "paams_loai_cong_trinh",
                "allow_on_submit": 1,
            },
            {
                "fieldname": "paams_geolocation",
                "label": "Vị trí & Ranh giới trên bản đồ",
                "fieldtype": "Geolocation",
                "insert_after": "paams_dia_chi",
                "allow_on_submit": 1,
            },
            {
                "fieldname": "paams_don_vi_quan_ly",
                "label": "Đơn vị quản lý trực tiếp",
                "fieldtype": "Data",
                "depends_on": "eval:doc.paams_loai=='Cong_trinh'",
                "insert_after": "paams_dia_chi",
                "allow_on_submit": 1,
            },
            {
                "fieldname": "paams_dien_tich_san",
                "label": "Diện tích sàn (m²)",
                "fieldtype": "Float",
                "depends_on": "eval:doc.paams_loai=='Cong_trinh'",
                "insert_after": "paams_don_vi_quan_ly",
                "allow_on_submit": 1,
            },
            {
                "fieldname": "paams_so_phong",
                "label": "Số phòng",
                "fieldtype": "Int",
                "depends_on": "eval:doc.paams_loai=='Cong_trinh'",
                "insert_after": "paams_dien_tich_san",
                "allow_on_submit": 1,
            },
            {
                "fieldname": "paams_nam_su_dung",
                "label": "Năm đưa vào sử dụng",
                "fieldtype": "Int",
                "insert_after": "paams_so_phong",
                "allow_on_submit": 1,
            },
            {
                "fieldname": "paams_muc_xuong_cap",
                "label": "Mức xuống cấp (PAAMS)",
                "fieldtype": "Select",
                "options": "Tốt\nXuống cấp nhẹ\nXuống cấp nghiêm trọng",
                "default": "Tốt",
                "insert_after": "paams_nam_su_dung",
                "in_list_view": 1,
                "read_only": 1,
                "allow_on_submit": 1,
            },
            {
                "fieldname": "paams_source_land_parcel",
                "label": "Thửa đất 5% nguồn gốc",
                "fieldtype": "Link",
                "options": "PAAMS Land Parcel",
                "insert_after": "paams_muc_xuong_cap",
                "read_only": 1,
            },
            {
                "fieldname": "paams_model",
                "label": "Model / Nhãn hiệu",
                "fieldtype": "Data",
                "depends_on": "eval:doc.paams_loai=='Thiet_bi'",
                "insert_after": "paams_source_land_parcel",
                "allow_on_submit": 1,
            },
            {
                "fieldname": "paams_nguon_hinh_thanh",
                "label": "Nguồn hình thành",
                "fieldtype": "Select",
                "options": "\nNgân sách xã\nCấp trên cấp\nTài trợ / Xã hội hóa\nChuyển đổi đất công ích",
                "insert_after": "paams_model",
                "allow_on_submit": 1,
            },
            {
                "fieldname": "paams_serial_no",
                "label": "Số Serial (Thiết bị)",
                "fieldtype": "Data",
                "depends_on": "eval:doc.paams_loai=='Thiet_bi'",
                "insert_after": "paams_nguon_hinh_thanh",
                "in_list_view": 1,
                "allow_on_submit": 1,
            },
            {
                "fieldname": "paams_nguoi_giu",
                "label": "Cán bộ giữ thiết bị",
                "fieldtype": "Link",
                "options": "User",
                "depends_on": "eval:doc.paams_loai=='Thiet_bi'",
                "insert_after": "paams_serial_no",
                "in_list_view": 1,
                "allow_on_submit": 1,
            },
            {
                "fieldname": "paams_tinh_trang_su_dung",
                "label": "Tình trạng sử dụng",
                "fieldtype": "Select",
                "options": "Đang sử dụng\nHư hỏng\nChờ thanh lý\nĐã thanh lý",
                "default": "Đang sử dụng",
                "insert_after": "paams_serial_no",
                "allow_on_submit": 1,
            },
            {
                "fieldname": "paams_qr_code_url",
                "label": "Đường dẫn QR hồ sơ",
                "fieldtype": "Data",
                "insert_after": "paams_tinh_trang_su_dung",
                "read_only": 1,
                "allow_on_submit": 1,
            },
        ],
        "Asset Maintenance": [
            {
                "fieldname": "paams_chi_phi_du_kien",
                "label": "Chi phí bảo trì dự kiến (PAAMS)",
                "fieldtype": "Currency",
                "insert_after": "maintenance_team",
                "in_list_view": 1,
            },
        ],
        "Asset Maintenance Log": [
            {
                "fieldname": "paams_chi_phi",
                "label": "Chi phí thực tế (PAAMS)",
                "fieldtype": "Currency",
                "insert_after": "maintenance_status",
            },
            {
                "fieldname": "paams_ngay_du_kien_moi",
                "label": "Ngày dự kiến mới (nếu dời)",
                "fieldtype": "Date",
                "insert_after": "paams_chi_phi",
                "allow_on_submit": 1,
            },
            {
                "fieldname": "paams_ly_do_doi_huy",
                "label": "Lý do dời / hủy đợt bảo trì",
                "fieldtype": "Small Text",
                "insert_after": "paams_ngay_du_kien_moi",
                "allow_on_submit": 1,
            },
            {
                "fieldname": "paams_bien_ban_nghiem_thu",
                "label": "Biên bản nghiệm thu",
                "fieldtype": "Attach",
                "insert_after": "paams_ly_do_doi_huy",
                "allow_on_submit": 1,
            },
            {
                "fieldname": "paams_location",
                "label": "Địa bàn (PAAMS)",
                "fieldtype": "Link",
                "options": "Location",
                "insert_after": "asset_name",
                "read_only": 1,
                "in_standard_filter": 1,
                "allow_on_submit": 1,
            },
        ],
        # P2-5: điểm áp User Permission theo Location cho kế hoạch / đợt bảo trì / điều chuyển
        "Asset Maintenance": [
            {
                "fieldname": "paams_location",
                "label": "Địa bàn (PAAMS)",
                "fieldtype": "Link",
                "options": "Location",
                "insert_after": "asset_name",
                "read_only": 1,
                "in_standard_filter": 1,
            }
        ],
        "Asset Movement": [
            {
                "fieldname": "paams_location",
                "label": "Địa bàn (PAAMS)",
                "fieldtype": "Link",
                "options": "Location",
                "insert_after": "company",
                "read_only": 1,
                "in_standard_filter": 1,
            }
        ],
        "Asset Movement Item": [
            {
                "fieldname": "paams_from_department",
                "label": "Từ phòng ban",
                "fieldtype": "Link",
                "options": "Department",
                "insert_after": "from_employee",
            },
            {
                "fieldname": "paams_to_department",
                "label": "Đến phòng ban",
                "fieldtype": "Link",
                "options": "Department",
                "insert_after": "to_employee",
            },
        ],
    }
    create_custom_fields(custom_fields, update=True)

    from paams.tai_san.hooks import backfill_paams_location

    backfill_paams_location()

    # Sự cố -> bảo trì đột xuất: ERPNext chỉ có Preventive/Calibration, bổ sung loại sửa chữa (Corrective)
    frappe.make_property_setter(
        {
            "doctype": "Asset Maintenance Task",
            "fieldname": "maintenance_type",
            "property": "options",
            "value": "Preventive Maintenance\nCalibration\nCorrective Maintenance",
            "property_type": "Text",
        },
        validate_fields_for_doctype=False,
    )

    # Ẩn custodian và department khỏi Hạ tầng công cộng (chỉ hiển thị cho Thiết bị)
    for fname in ("custodian", "department"):
        frappe.make_property_setter(
            {
                "doctype": "Asset",
                "fieldname": fname,
                "property": "depends_on",
                "value": "eval:doc.paams_loai=='Thiet_bi'",
                "property_type": "Data",
            },
            validate_fields_for_doctype=False,
        )


def ensure_default_settings():
    """Populate default values on PAAMS Settings if DocType is already synced."""
    if not frappe.db.exists("DocType", "PAAMS Settings"):
        return

    settings = frappe.get_single("PAAMS Settings")
    defaults = {
        "lease_notice_days": 90,
        "lease_warning_days": 60,
        "lease_urgent_days": 30,
        "idle_land_days": 90,
        "cpi_remind_month": 57,
        "maintenance_due_days": 15,
        "campaign_period": "Quy",
        "campaign_day": 15,
        "big_plan_threshold": 50000000,
        "ai_timeout_s": 15,
        "ai_runtime_mode": "cloud_hybrid",
        "ai_local_model": "qwen3:1.7b",
        "ai_embedding_model": "gemini-embedding-001",
        "ai_rag_min_score": 0.35,
        "ai_max_history_turns": 6,
    }
    changed = False
    for key, val in defaults.items():
        if settings.get(key) in (None, "", 0):
            settings.set(key, val)
            changed = True
    if frappe.db.get_value("Singles", {"doctype": "PAAMS Settings", "field": "ai_chat_enabled"}, "value", order_by=None) is None:
        settings.set("ai_chat_enabled", 1)
        changed = True
    if changed:
        settings.save(ignore_permissions=True)


def ensure_workflows():
    """Ensure Workflows for PAAMS Land Lease (Leader signs & approves) and Asset Maintenance (big plan approval)."""
    for state_name, style in [
        ("Dự thảo", ""),
        ("Chờ duyệt ký", "Info"),
        ("Hiệu lực", "Success"),
        ("Chờ duyệt thanh lý", "Warning"),
        ("Hết hạn", "Warning"),
        ("Thanh lý", "Danger"),
        ("Lưu trữ", "Inverse"),
        ("Chờ Lãnh đạo duyệt", "Warning"),
        ("Đã duyệt", "Success"),
    ]:
        if not frappe.db.exists("Workflow State", state_name):
            frappe.get_doc(
                {
                    "doctype": "Workflow State",
                    "workflow_state_name": state_name,
                    "style": style,
                }
            ).insert(ignore_permissions=True)

    for action_name in [
        "Trình duyệt ký",
        "Phê duyệt & Ký HĐ",
        "Trả lại sửa",
        "Đề xuất Thanh lý",
        "Duyệt Thanh lý",
        "Từ chối Thanh lý",
        "Đánh dấu Hết hạn",
        "Lưu trữ hồ sơ",
        "Kích hoạt kế hoạch",
        "Trình Lãnh đạo duyệt",
        "Phê duyệt kế hoạch",
        "Yêu cầu chỉnh sửa",
    ]:
        if not frappe.db.exists("Workflow Action Master", action_name):
            frappe.get_doc(
                {
                    "doctype": "Workflow Action Master",
                    "workflow_action_name": action_name,
                }
            ).insert(ignore_permissions=True)

    if frappe.db.exists("DocType", "PAAMS Land Lease"):
        lease_states = [
            {"state": "Dự thảo", "doc_status": "0", "allow_edit": "PAAMS Land Officer"},
            {"state": "Chờ duyệt ký", "doc_status": "0", "allow_edit": "PAAMS Leader"},
            {"state": "Hiệu lực", "doc_status": "1", "allow_edit": "PAAMS Land Officer"},
            {"state": "Chờ duyệt thanh lý", "doc_status": "1", "allow_edit": "PAAMS Leader"},
            {"state": "Hết hạn", "doc_status": "1", "allow_edit": "PAAMS Land Officer"},
            {"state": "Thanh lý", "doc_status": "1", "allow_edit": "PAAMS Leader"},
            {"state": "Lưu trữ", "doc_status": "1", "allow_edit": "PAAMS Admin"},
        ]
        lease_transitions = [
            {"state": "Dự thảo", "action": "Trình duyệt ký", "next_state": "Chờ duyệt ký", "allowed": "PAAMS Land Officer"},
            {"state": "Chờ duyệt ký", "action": "Phê duyệt & Ký HĐ", "next_state": "Hiệu lực", "allowed": "PAAMS Leader"},
            {"state": "Chờ duyệt ký", "action": "Trả lại sửa", "next_state": "Dự thảo", "allowed": "PAAMS Leader"},
            {"state": "Hiệu lực", "action": "Đề xuất Thanh lý", "next_state": "Chờ duyệt thanh lý", "allowed": "PAAMS Land Officer"},
            {"state": "Chờ duyệt thanh lý", "action": "Duyệt Thanh lý", "next_state": "Thanh lý", "allowed": "PAAMS Leader"},
            {"state": "Chờ duyệt thanh lý", "action": "Từ chối Thanh lý", "next_state": "Hiệu lực", "allowed": "PAAMS Leader"},
            {"state": "Hiệu lực", "action": "Đánh dấu Hết hạn", "next_state": "Hết hạn", "allowed": "PAAMS Land Officer"},
            {"state": "Hết hạn", "action": "Lưu trữ hồ sơ", "next_state": "Lưu trữ", "allowed": "PAAMS Land Officer"},
            {"state": "Thanh lý", "action": "Lưu trữ hồ sơ", "next_state": "Lưu trữ", "allowed": "PAAMS Land Officer"},
        ]
        if frappe.db.exists("Workflow", "Vòng đời hợp đồng"):
            wf = frappe.get_doc("Workflow", "Vòng đời hợp đồng")
            wf.states = []
            wf.transitions = []
            for s in lease_states:
                wf.append("states", s)
            for t in lease_transitions:
                wf.append("transitions", t)
            wf.save(ignore_permissions=True)
        else:
            frappe.get_doc(
                {
                    "doctype": "Workflow",
                    "workflow_name": "Vòng đời hợp đồng",
                    "document_type": "PAAMS Land Lease",
                    "is_active": 1,
                    "send_email_alert": 0,
                    "workflow_state_field": "workflow_state",
                    "states": lease_states,
                    "transitions": lease_transitions,
                }
            ).insert(ignore_permissions=True)

    if frappe.db.exists("DocType", "Asset Maintenance"):
        maint_states = [
            {"state": "Dự thảo", "doc_status": "0", "allow_edit": "PAAMS Asset Officer"},
            {"state": "Chờ Lãnh đạo duyệt", "doc_status": "0", "allow_edit": "PAAMS Leader"},
            {"state": "Đã duyệt", "doc_status": "0", "allow_edit": "PAAMS Asset Officer"},
        ]
        maint_transitions = [
            {
                "state": "Dự thảo",
                "action": "Kích hoạt kế hoạch",
                "next_state": "Đã duyệt",
                "allowed": "PAAMS Asset Officer",
                "condition": "float(doc.paams_chi_phi_du_kien or 0) <= float(frappe.db.get_value('PAAMS Settings', None, 'big_plan_threshold') or 50000000)",
            },
            {
                "state": "Dự thảo",
                "action": "Trình Lãnh đạo duyệt",
                "next_state": "Chờ Lãnh đạo duyệt",
                "allowed": "PAAMS Asset Officer",
            },
            {
                "state": "Chờ Lãnh đạo duyệt",
                "action": "Phê duyệt kế hoạch",
                "next_state": "Đã duyệt",
                "allowed": "PAAMS Leader",
            },
            {
                "state": "Chờ Lãnh đạo duyệt",
                "action": "Yêu cầu chỉnh sửa",
                "next_state": "Dự thảo",
                "allowed": "PAAMS Leader",
            },
        ]
        if frappe.db.exists("Workflow", "Duyệt kế hoạch bảo trì lớn"):
            wf = frappe.get_doc("Workflow", "Duyệt kế hoạch bảo trì lớn")
            wf.states = []
            wf.transitions = []
            for s in maint_states:
                wf.append("states", s)
            for t in maint_transitions:
                wf.append("transitions", t)
            wf.save(ignore_permissions=True)
        else:
            frappe.get_doc(
                {
                    "doctype": "Workflow",
                    "workflow_name": "Duyệt kế hoạch bảo trì lớn",
                    "document_type": "Asset Maintenance",
                    "is_active": 1,
                    "send_email_alert": 0,
                    "workflow_state_field": "workflow_state",
                    "states": maint_states,
                    "transitions": maint_transitions,
                }
            ).insert(ignore_permissions=True)


def ensure_audit_immutability_trigger():
    """Install PostgreSQL BEFORE UPDATE OR DELETE trigger on tabPAAMS Audit Log."""
    if frappe.db.db_type != "postgres":
        return
    if not frappe.db.exists("DocType", "PAAMS Audit Log"):
        return

    frappe.db.sql(
        """
        CREATE OR REPLACE FUNCTION paams_prevent_audit_mutation()
        RETURNS trigger AS $$
        BEGIN
            RAISE EXCEPTION 'PAAMS Audit Log is immutable: % is not allowed', TG_OP;
        END;
        $$ LANGUAGE plpgsql;
        """
    )
    frappe.db.sql(
        """
        DROP TRIGGER IF EXISTS trg_paams_audit_immutable ON "tabPAAMS Audit Log";
        CREATE TRIGGER trg_paams_audit_immutable
        BEFORE UPDATE OR DELETE ON "tabPAAMS Audit Log"
        FOR EACH ROW
        EXECUTE FUNCTION paams_prevent_audit_mutation();
        """
    )
    if frappe.db.exists("DocType", "PAAMS AI Footprint"):
        frappe.db.sql(
            """
            DROP TRIGGER IF EXISTS trg_paams_ai_footprint_immutable ON "tabPAAMS AI Footprint";
            CREATE TRIGGER trg_paams_ai_footprint_immutable
            BEFORE UPDATE OR DELETE ON "tabPAAMS AI Footprint"
            FOR EACH ROW
            EXECUTE FUNCTION paams_prevent_audit_mutation();
            """
        )


def ensure_default_legal_policies():
    """Seed baseline 2026 legal policies (Legal Rule Versioning)."""
    if not frappe.db.exists("DocType", "PAAMS Legal Policy"):
        return

    from paams.paams_core.policy import DEFAULT_POLICIES

    has_url_col = frappe.db.has_column("PAAMS Legal Policy", "legal_url")
    for code, (val, dtype, ref, url) in DEFAULT_POLICIES.items():
        existing = frappe.db.get_value(
            "PAAMS Legal Policy", {"policy_code": code, "effective_from": "2026-01-01"}, "name"
        )
        if not existing:
            payload = {
                "doctype": "PAAMS Legal Policy",
                "policy_code": code,
                "value": str(val),
                "data_type": dtype,
                "legal_ref": ref,
                "effective_from": "2026-01-01",
                "is_active": 1,
            }
            if has_url_col:
                payload["legal_url"] = url
            frappe.get_doc(payload).insert(ignore_permissions=True)
        elif has_url_col and not frappe.db.get_value("PAAMS Legal Policy", existing, "legal_url"):
            frappe.db.set_value("PAAMS Legal Policy", existing, "legal_url", url)


def ensure_pgvector_chunk_table():
    """Ensure pgvector RAG table paams_chunk and HNSW index exist on PostgreSQL."""
    if frappe.db.db_type != "postgres":
        return

    frappe.db.sql("CREATE EXTENSION IF NOT EXISTS vector;")
    frappe.db.sql(
        """
        CREATE TABLE IF NOT EXISTS paams_chunk (
            id BIGSERIAL PRIMARY KEY,
            source_doctype VARCHAR(140) NOT NULL,
            source_name VARCHAR(140) NOT NULL,
            page INT DEFAULT 1,
            content TEXT NOT NULL,
            content_hash VARCHAR(64),
            model_version VARCHAR(140),
            location VARCHAR(140),
            embedding vector(1024),
            created_at TIMESTAMPTZ DEFAULT NOW()
        );
        """
    )
    frappe.db.sql(
        """
        CREATE INDEX IF NOT EXISTS idx_paams_chunk_embedding_hnsw
        ON paams_chunk USING hnsw (embedding vector_cosine_ops);
        """
    )
    frappe.db.sql("ALTER TABLE paams_chunk ADD COLUMN IF NOT EXISTS search_tsv tsvector;")
    frappe.db.sql("ALTER TABLE paams_chunk ADD COLUMN IF NOT EXISTS allowed_roles TEXT[];")
    frappe.db.sql("ALTER TABLE paams_chunk ADD COLUMN IF NOT EXISTS external_url TEXT;")
    frappe.db.sql(
        "CREATE INDEX IF NOT EXISTS idx_paams_chunk_tsv ON paams_chunk USING gin (search_tsv);"
    )
    frappe.db.sql(
        "CREATE INDEX IF NOT EXISTS idx_paams_chunk_model ON paams_chunk (model_version);"
    )
    frappe.db.sql(
        "UPDATE paams_chunk SET search_tsv = to_tsvector('simple', coalesce(content, '')) WHERE search_tsv IS NULL;"
    )


def ensure_paams_workspace():
    """Create/update the PAAMS Desk Workspace, group PAAMS DocTypes into cards, and declutter Desk sidebar."""
    if not frappe.db.exists("DocType", "Workspace"):
        return

    shortcuts = [
        {
            "label": "Mở PAAMS Web UI (5174)",
            "type": "URL",
            "url": "http://localhost:5174",
            "color": "Blue",
        },
        {
            "label": "Thửa đất 5%",
            "type": "DocType",
            "link_to": "PAAMS Land Parcel",
            "color": "Green",
        },
        {
            "label": "Hợp đồng thuê đất",
            "type": "DocType",
            "link_to": "PAAMS Land Lease",
            "color": "Orange",
        },
        {
            "label": "Tài sản công",
            "type": "DocType",
            "link_to": "Asset",
            "color": "Cyan",
        },
        {
            "label": "Nhiệm vụ rà soát",
            "type": "DocType",
            "link_to": "PAAMS Review Task",
            "color": "Red",
        },
        {
            "label": "Sự cố tài sản",
            "type": "DocType",
            "link_to": "PAAMS Incident",
            "color": "Yellow",
        },
        {
            "label": "Cấu hình PAAMS",
            "type": "DocType",
            "link_to": "PAAMS Settings",
            "color": "Grey",
        },
        {
            "label": "Nhật ký kiểm toán",
            "type": "DocType",
            "link_to": "PAAMS Audit Log",
            "color": "Purple",
        },
    ]

    # Filter out any DocType shortcuts whose DocType isn't synced yet
    valid_shortcuts = [
        s for s in shortcuts
        if s["type"] == "URL" or frappe.db.exists("DocType", s["link_to"])
    ]

    card_groups = [
        (
            "Quỹ đất & Cho thuê (5%)",
            [
                ("Thửa đất công ích (5%)", "PAAMS Land Parcel"),
                ("Bên thuê đất", "PAAMS Lessee"),
                ("Hợp đồng thuê đất", "PAAMS Land Lease"),
                ("Đấu giá quyền thuê đất", "PAAMS Land Auction"),
                ("Biên bản bàn giao đất", "PAAMS Lease Handover"),
                ("Bảng giá đất", "PAAMS Land Price Table"),
                ("Hệ số K giá đất", "PAAMS Land Price K Factor"),
            ],
        ),
        (
            "Giám sát & Biến động đất",
            [
                ("Kiểm tra hiện trạng đất", "PAAMS Land Inspection"),
                ("Vi phạm đất công ích", "PAAMS Land Violation"),
                ("Thu hồi đất công ích", "PAAMS Land Recovery"),
                ("Rà soát nguồn gốc đất", "PAAMS Land Origin Review"),
                ("Biến động trạng thái đất", "PAAMS Land Status Change"),
            ],
        ),
        (
            "Tài sản công & Bảo trì",
            [
                ("Tài sản & Công trình công", "Asset"),
                ("Kế hoạch bảo trì", "Asset Maintenance"),
                ("Nhật ký bảo trì", "Asset Maintenance Log"),
                ("Điều chuyển tài sản", "Asset Movement"),
                ("Đánh giá xuống cấp", "PAAMS Condition Assessment"),
                ("Sự cố tài sản", "PAAMS Incident"),
            ],
        ),
        (
            "Rà soát & Kiểm kê",
            [
                ("Nhiệm vụ rà soát / Cảnh báo", "PAAMS Review Task"),
                ("Đợt kiểm kê định kỳ", "PAAMS Inventory Campaign"),
            ],
        ),
        (
            "Hồ sơ, Pháp lý & Kiểm toán",
            [
                ("Kho hồ sơ số hóa", "PAAMS Document"),
                ("Quy định pháp lý (Versioning)", "PAAMS Legal Policy"),
                ("Nhật ký kiểm toán (Bất biến)", "PAAMS Audit Log"),
                ("Cấu hình PAAMS", "PAAMS Settings"),
            ],
        ),
        (
            "Trợ lý AI & Quản trị",
            [
                ("Bản tin tổng hợp AI", "PAAMS AI Digest"),
                ("Nhật ký truy vết AI", "PAAMS AI Footprint"),
                ("Địa bàn / Thôn", "Location"),
                ("Người dùng (Users)", "User"),
                ("Phân quyền (Roles)", "Role"),
            ],
        ),
    ]

    links = []
    valid_card_names = []
    for card_name, items in card_groups:
        existing_items = [(label, dt) for label, dt in items if frappe.db.exists("DocType", dt)]
        if not existing_items:
            continue
        valid_card_names.append(card_name)
        links.append(
            {
                "type": "Card Break",
                "label": card_name,
                "link_count": len(existing_items),
            }
        )
        for label, dt in existing_items:
            links.append(
                {
                    "type": "Link",
                    "label": label,
                    "link_type": "DocType",
                    "link_to": dt,
                }
            )

    content_blocks = [
        {
            "type": "header",
            "data": {
                "text": '<span class="h4"><b>PAAMS — Quản trị Hệ thống &amp; Dữ liệu gốc (Port 8080)</b></span>',
                "col": 12,
            },
        },
        {
            "type": "paragraph",
            "data": {
                "text": "Khu vực quản trị Frappe/ERPNext Desk của dự án PAAMS. Tất cả DocType được gom nhóm theo phân hệ bên dưới; bấm <b>Mở PAAMS Web UI (5174)</b> để sang giao diện nghiệp vụ chính.",
                "col": 12,
            },
        },
        {
            "type": "header",
            "data": {
                "text": '<span class="h5"><b>Truy cập nhanh</b></span>',
                "col": 12,
            },
        },
    ]
    for sc in valid_shortcuts:
        content_blocks.append(
            {
                "type": "shortcut",
                "data": {"shortcut_name": sc["label"], "col": 3},
            }
        )

    content_blocks.append({"type": "spacer", "data": {"col": 12}})
    content_blocks.append(
        {
            "type": "header",
            "data": {
                "text": '<span class="h5"><b>Phân hệ PAAMS</b></span>',
                "col": 12,
            },
        }
    )
    for card_name in valid_card_names:
        content_blocks.append(
            {
                "type": "card",
                "data": {"card_name": card_name, "col": 4},
            }
        )

    workspace_name = "PAAMS"
    if frappe.db.exists("Workspace", workspace_name):
        ws = frappe.get_doc("Workspace", workspace_name)
        ws.shortcuts = []
        ws.links = []
    else:
        ws = frappe.new_doc("Workspace")
        ws.name = workspace_name
        ws.label = workspace_name

    ws.title = "PAAMS"
    ws.module = "PAAMS Core"
    ws.icon = "organization"
    ws.public = 1
    ws.is_hidden = 0
    ws.sequence_id = 0.1
    ws.content = json.dumps(content_blocks, ensure_ascii=False)

    for sc in valid_shortcuts:
        ws.append("shortcuts", sc)
    for lnk in links:
        ws.append("links", lnk)

    ws.flags.ignore_permissions = True
    ws.save(ignore_permissions=True)

    # Hide noisy unrelated ERPNext workspaces so PAAMS stands out in the Desk sidebar
    hidden_workspaces = [
        "Accounting",
        "Payables",
        "Receivables",
        "Buying",
        "Financial Reports",
        "Selling",
        "Stock",
        "Manufacturing",
        "Quality",
        "Projects",
        "Support",
        "CRM",
        "Website",
        "ERPNext Integrations",
        "Welcome Workspace",
    ]
    for name in hidden_workspaces:
        if frappe.db.exists("Workspace", name):
            frappe.db.set_value("Workspace", name, "is_hidden", 1, update_modified=False)

    # Set default workspace for Administrator so opening http://localhost:8080/app lands on PAAMS
    if frappe.db.exists("User", "Administrator"):
        frappe.db.set_value("User", "Administrator", "default_workspace", "PAAMS", update_modified=False)

    # Update Website Settings app_name for clearer branding
    if frappe.db.exists("DocType", "Website Settings"):
        frappe.db.set_single_value("Website Settings", "app_name", "PAAMS Admin")

    frappe.db.commit()
