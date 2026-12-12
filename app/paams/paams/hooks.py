app_name = "paams"
app_title = "PAAMS"
app_publisher = "PAAMS Team"
app_description = "Public Asset Administration & Management System"
app_email = "paams@example.local"
app_license = "mit"
required_apps = ["erpnext"]

after_install = "paams.paams_core.setup.install.after_install"
after_migrate = "paams.paams_core.setup.install.after_migrate"

fixtures = [
    {
        "dt": "Role",
        "filters": [
            [
                "name",
                "in",
                [
                    "PAAMS Land Officer",
                    "PAAMS Asset Officer",
                    "PAAMS Leader",
                    "PAAMS Admin",
                    "PAAMS AI",
                ],
            ]
        ],
    },
    {
        "dt": "Custom Field",
        "filters": [["fieldname", "like", "paams_%"]],
    },
]

scheduler_events = {
    "daily": [
        "paams.review.tasks.scan_lease_expiry",
        "paams.review.tasks.scan_maintenance_due",
        "paams.review.tasks.open_periodic_campaign",
        "paams.review.tasks.scan_cpi_milestone",
        "paams.review.tasks.scan_idle_land",
        "paams.review.tasks.scan_overdue_rent",
        "paams.review.tasks.scan_60_day_deadlines",
    ],
    "weekly": [
        "paams.paams_core.integrity.verify_documents_integrity",
    ],
    "cron": {
        "0 7 * * *": ["paams.ai.digest.enqueue_all"],
    },
}

doc_events = {
    "Asset": {
        "validate": "paams.tai_san.hooks.validate_asset",
    },
    "Asset Maintenance": {
        "validate": "paams.tai_san.hooks.set_paams_location",
    },
    "Asset Movement": {
        "validate": "paams.tai_san.hooks.set_paams_location",
    },
    "Asset Maintenance Log": {
        "validate": [
            "paams.tai_san.hooks.set_paams_location",
            "paams.tai_san.hooks.validate_maintenance_log",
        ],
        "on_update": "paams.review.hooks.close_tasks_if_maintenance_done",
        "on_submit": "paams.review.hooks.close_tasks_if_maintenance_done",
        "on_cancel": "paams.review.hooks.close_tasks_if_maintenance_done",
    },
    "PAAMS Land Lease": {
        "on_update_after_submit": "paams.review.hooks.close_tasks_if_lease_ended",
        "on_cancel": "paams.review.hooks.close_tasks_if_lease_ended",
    },
    "PAAMS Inventory Campaign": {
        "on_update": "paams.review.hooks.close_tasks_if_campaign_done",
    },
    "PAAMS Incident": {
        "on_update": "paams.review.hooks.close_tasks_if_incident_resolved",
    },
    "PAAMS Document": {
        "on_update": "paams.ai.rag.enqueue_document_ingest",
    },
}
