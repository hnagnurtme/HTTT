-- Cài pgvector vào `postgres` và `template1`: database mỗi site (tạo bởi bench new-site bằng
-- user riêng, không phải superuser) kế thừa extension từ template1.
CREATE EXTENSION IF NOT EXISTS vector;
\connect template1
CREATE EXTENSION IF NOT EXISTS vector;
