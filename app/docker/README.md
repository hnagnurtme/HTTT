# PAAMS Docker Stack — Hướng dẫn Sprint 0 & Triển khai

Thư mục `app/docker/` cung cấp bộ **Docker Compose** đóng gói chạy thật cho **PAAMS** trên nền **Frappe / ERPNext v15** (`frappe/erpnext:v15.128.0`), hỗ trợ đầy đủ 2 chế độ:
1. **Kiến trúc mục tiêu (`compose.postgres.yaml`):** **1 database duy nhất `pgvector/pgvector:pg16`** cho cả bảng nghiệp vụ ERPNext/PAAMS (`tab*`) và vector RAG (`paams_chunk`).
2. **Kiến trúc dự phòng (`compose.fallback.yaml`):** **MariaDB 11.8** cho Frappe/ERPNext + **`pgvector/pgvector:pg16`** riêng cho AI Vector & Audit Log (dùng nếu Sprint 0 phát hiện lỗi SQL không vá nhanh được ở ERPNext Assets trên PostgreSQL).

---

## 1. Chuẩn bị

```bash
cd app/docker
cp -n .env.example .env
```

> Lưu ý port mặc định trong `.env` đã tránh xung đột với Postgres local trên `5432`:
> - Giao diện PAAMS React (`paams-ui`, Vite HMR): `http://localhost:5174`
> - Giao diện ERPNext gốc / Frappe Desk (`frontend` NGINX): `http://localhost:8080`
> - PostgreSQL (`pgvector:pg16`): `127.0.0.1:5433`
> - MariaDB (chế độ dự phòng): `127.0.0.1:3307`

---

## 2. Chạy Sprint 0 — Phương án Mục tiêu (1 PostgreSQL 16 + pgvector)

### Bước 2.1. Build image & khởi động toàn bộ stack
```bash
docker compose -f compose.yaml -f compose.postgres.yaml up -d --build
```

Theo dõi container `configurator` hoàn tất và `backend`, `frontend` lên trạng thái `Up`:
```bash
docker compose -f compose.yaml -f compose.postgres.yaml ps
```

### Bước 2.2. Tạo site `xa-a.localhost`, cài ERPNext và bật `pgvector`
```bash
docker compose -f compose.yaml -f compose.postgres.yaml exec backend bash /opt/paams-scripts/init-site.sh
```

### Bước 2.3. Chạy Sprint 0 Spike kiểm chứng ERPNext Assets + pgvector HNSW
```bash
docker compose -f compose.yaml -f compose.postgres.yaml exec backend \
  /home/frappe/frappe-bench/env/bin/python /opt/paams-scripts/sprint0_spike.py
```

Nếu toàn bộ bước `1..10` đều `PASS`: giữ kiến trúc **1 PostgreSQL 16 + pgvector** và chuyển sang Sprint 1 (`bench new-app paams`).

---

## 3. Chuyển sang Phương án Dự phòng (MariaDB + pgvector riêng)

Nếu Bước 2.3 gặp lỗi SQL ở `Asset` / `Asset Movement` / `Asset Maintenance` không xử lý được trong 3 ngày:

```bash
# Dọn stack & volume Postgres cũ
docker compose -f compose.yaml -f compose.postgres.yaml down -v

# Khởi động stack Dự phòng (MariaDB cho ERPNext + pgvector riêng cho AI)
docker compose -f compose.yaml -f compose.fallback.yaml up -d --build
docker compose -f compose.yaml -f compose.fallback.yaml exec backend bash /opt/paams-scripts/init-site.sh
docker compose -f compose.yaml -f compose.fallback.yaml exec backend \
  /home/frappe/frappe-bench/env/bin/python /opt/paams-scripts/sprint0_spike.py
```

---

## 4. Lệnh quản trị thường dùng

```bash
# Xem log backend / worker
docker compose -f compose.yaml -f compose.postgres.yaml logs -f backend queue-long scheduler

# Mở bench console
docker compose -f compose.yaml -f compose.postgres.yaml exec backend bench --site xa-a.localhost console

# Dừng stack (giữ dữ liệu volume)
docker compose -f compose.yaml -f compose.postgres.yaml down
```
