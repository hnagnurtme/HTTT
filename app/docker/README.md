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

Stack chạy **1 bộ dịch vụ, 2 site** (mỗi site 1 database Postgres riêng), nginx chọn site theo `Host`:

| Địa phương | ERPNext (Desk) | PAAMS UI |
|---|---|---|
| Xã Nam Phước, TP Đà Nẵng | http://nam-phuoc.localhost:8080 | http://localhost:5174 |
| Xã Duy Xuyên, TP Đà Nẵng | http://duy-xuyen.localhost:8080 | http://localhost:5175 |

> PostgreSQL (`pgvector:pg16`): `127.0.0.1:5433`. MariaDB (dự phòng): `127.0.0.1:3307`.

---

## 2. Chạy Sprint 0 — Phương án Mục tiêu (1 PostgreSQL 16 + pgvector)

### Bước 2.1. Build image & khởi động
```bash
docker compose -f compose.yaml -f compose.postgres.yaml up -d --build
```

### Bước 2.2. Tạo 2 site (ERPNext + paams + pgvector)
```bash
docker compose -f compose.yaml -f compose.postgres.yaml exec backend bash /opt/paams-scripts/init-site.sh
```
`init-site.sh` lặp qua biến `SITES` trong `.env`. Extension `vector` được cài sẵn vào `template1` (xem `scripts/init-pgvector.sql`) để database của site kế thừa. Nếu volume `pg-data` đã tạo trước khi có dòng này, chạy một lần: `docker compose ... exec db psql -U postgres -d template1 -c "CREATE EXTENSION IF NOT EXISTS vector;"`.

### Bước 2.3. Seed dữ liệu demo (idempotent, chạy cho từng site)
```bash
for s in nam-phuoc duy-xuyen; do
  printf 'import paams.demo.seed as s\ns.run()\n' | \
    docker compose -f compose.yaml -f compose.postgres.yaml exec -T backend bench --site $s.localhost console
done
```
Mỗi site: ~60 thửa đất, 30 hộ thuê, 25 hợp đồng, 50 tài sản. Dữ liệu địa danh ở `app/paams/paams/demo/data/*.json` (thôn lấy từ Wikipedia, **chưa xác minh**: `[CẦN KIỂM]`). Họ tên, CCCD, SĐT, diện tích, giá trị là dữ liệu giả.

Tài khoản mỗi site (mật khẩu `paams_user_123`; `Administrator` / `admin`):
`diachinh@<site>.local`, `csvc@<site>.local`, `lanhdao@<site>.local`, `quantri@<site>.local` với `<site>` là `nam-phuoc` hoặc `duy-xuyen`.

### Bước 2.4. Chạy Sprint 0 Spike (tuỳ chọn)
```bash
docker compose -f compose.yaml -f compose.postgres.yaml exec -e SITE_NAME=nam-phuoc.localhost backend \
  /home/frappe/frappe-bench/env/bin/python /opt/paams-scripts/sprint0_spike.py
```

### Xóa sạch và dựng lại
```bash
docker compose -f compose.yaml -f compose.postgres.yaml down -v   # xóa MỌI volume của stack này
```
rồi lặp lại Bước 2.1 đến 2.3.

---

## 3. Chuyển sang Phương án Dự phòng (MariaDB + pgvector riêng)

Nếu Bước 2.3 gặp lỗi SQL ở `Asset` / `Asset Movement` / `Asset Maintenance` không xử lý được trong 3 ngày:

```bash
# Dọn stack & volume Postgres cũ
docker compose -f compose.yaml -f compose.postgres.yaml down -v

# Khởi động stack Dự phòng (MariaDB cho ERPNext + pgvector riêng cho AI)
docker compose -f compose.yaml -f compose.fallback.yaml up -d --build
docker compose -f compose.yaml -f compose.fallback.yaml exec backend bash /opt/paams-scripts/init-site.sh
```

---

## 4. Lệnh quản trị thường dùng

```bash
# Xem log backend / worker
docker compose -f compose.yaml -f compose.postgres.yaml logs -f backend queue-long scheduler

# Mở bench console
docker compose -f compose.yaml -f compose.postgres.yaml exec backend bench --site nam-phuoc.localhost console

# Dừng stack (giữ dữ liệu volume)
docker compose -f compose.yaml -f compose.postgres.yaml down
```
