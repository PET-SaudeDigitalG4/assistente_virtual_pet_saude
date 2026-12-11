#!/bin/sh
set -e

# Cria o banco do bot se ainda não existir (o Postgres só cria o POSTGRES_DB da Evolution)
python - <<'PY'
import os
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

url = make_url(os.environ["DATABASE_URL"])
admin = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
with admin.connect() as conn:
    if not conn.scalar(text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": url.database}):
        conn.execute(text(f'CREATE DATABASE "{url.database}"'))
admin.dispose()
PY

(cd api && alembic upgrade head)

# Workers via WEB_CONCURRENCY (padrão 1). Cada worker carrega o modelo e o índice FAISS na memória.
exec uvicorn api.main:app --host 0.0.0.0 --port 8000
