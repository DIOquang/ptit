#!/bin/sh
# Sinh observability/.env với mật khẩu ngẫu nhiên. Không ghi đè file đã có.
set -eu
cd "$(dirname "$0")"
[ $# -eq 1 ] || { echo "Cách dùng: ./setup_env.sh <email đăng nhập Langfuse>" >&2; exit 1; }
[ ! -e .env ] || { echo ".env đã tồn tại; xóa nó (và chạy 'docker compose down -v') nếu muốn tạo lại." >&2; exit 1; }

rand() { openssl rand -hex "${1:-24}"; }
PK="pk-lf-$(rand 16)"
SK="sk-lf-$(rand 16)"
PASSWORD="$(rand 12)"
umask 077
cat > .env <<ENV
POSTGRES_PASSWORD=$(rand)
SALT=$(rand)
ENCRYPTION_KEY=$(rand 32)
NEXTAUTH_SECRET=$(rand 32)
CLICKHOUSE_PASSWORD=$(rand)
REDIS_AUTH=$(rand)
MINIO_ROOT_PASSWORD=$(rand)
LANGFUSE_INIT_PROJECT_PUBLIC_KEY=$PK
LANGFUSE_INIT_PROJECT_SECRET_KEY=$SK
LANGFUSE_INIT_USER_EMAIL=$1
LANGFUSE_INIT_USER_PASSWORD=$PASSWORD
ENV
cat <<MSG
Đã tạo observability/.env. Mật khẩu đăng nhập Langfuse nằm ở LANGFUSE_INIT_USER_PASSWORD trong file đó.

Thêm vào backend/.env để chatbot gửi trace:
LANGFUSE_PUBLIC_KEY=$PK
LANGFUSE_SECRET_KEY=$SK
LANGFUSE_BASE_URL=http://localhost:3100
ADMIN_EMAILS=<email tài khoản giáo viên quản trị trong ứng dụng>
MSG
