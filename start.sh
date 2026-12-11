#!/bin/sh
set -e

# Cria o banco do bot se ainda não existir (o Postgres só cria o POSTGRES_DB da Evolution)
python -c "import os; from sqlalchemy_utils import database_exists, create_database; u = os.environ['DATABASE_URL']; database_exists(u) or create_database(u)"

(cd api && alembic upgrade head)

# 1 worker só: o lock por número em api/routes/webhook.py vive na memória do processo
exec uvicorn api.main:app --host 0.0.0.0 --port 8000
