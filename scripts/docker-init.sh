#!/bin/bash
set -e

echo "=== English Tutor Backend ==="

# ── Wait for database to be ready ────────────────────────────────────────────
echo "⏳ Waiting for database..."
for i in {1..30}; do
  python3 -c "
import asyncio, sys, os
sys.path.insert(0, '/app')
from sqlalchemy.ext.asyncio import create_async_engine
db_url = os.getenv('DATABASE_URL', 'sqlite+aiosqlite:///./english_tutor.db')
async def check():
    e = create_async_engine(db_url)
    async with e.connect() as conn:
        await conn.execute(__import__('sqlalchemy').text('SELECT 1'))
    await e.dispose()
try:
    asyncio.run(check())
    print('DB ready')
    sys.exit(0)
except Exception as ex:
    print(f'  waiting... ({ex.__class__.__name__})')
    sys.exit(1)
" && { echo "✅ Database is ready"; break; } || sleep 2

  if [ $i -eq 30 ]; then
    echo "❌ Database not ready after 60 seconds. Exiting."
    exit 1
  fi
done

# ── Seed curriculum data (idempotent — safe to re-run) ───────────────────────
echo "🌱 Running database setup and seeding..."
# setup_db.py is at project root level, data/ is mounted at /app/data
# We cd to the correct dir so relative paths work
cd /
python3 /app/../scripts/setup_db.py 2>&1 || {
  echo "⚠️  setup_db.py had issues (non-fatal) — continuing startup"
}
cd /app

# ── Start the FastAPI server ──────────────────────────────────────────────────
echo "🚀 Starting FastAPI on 0.0.0.0:8000..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
