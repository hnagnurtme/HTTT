# PAAMS ERPNext v15 Custom Image (Multi-arch: arm64 / amd64)
ARG ERPNEXT_VERSION=v15.128.0
FROM frappe/erpnext:${ERPNEXT_VERSION}

USER frappe
WORKDIR /home/frappe/frappe-bench

# Đảm bảo driver PostgreSQL (psycopg2-binary), client pgvector và qrcode cho tem tài sản
RUN /home/frappe/frappe-bench/env/bin/pip install --no-cache-dir \
    psycopg2-binary \
    pgvector \
    "qrcode[pil]"

# [Sprint 1+] Khi có app `paams` trong `app/paams`, bỏ comment 2 dòng dưới để đóng gói vào image:
# COPY --chown=frappe:0 ../paams /home/frappe/frappe-bench/apps/paams
# RUN /home/frappe/frappe-bench/env/bin/pip install --no-cache-dir -e /home/frappe/frappe-bench/apps/paams
