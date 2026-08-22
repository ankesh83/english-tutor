FROM python:3.12-slim

# System deps: espeak-ng (phonemizer), ffmpeg (audio conversion), libsndfile (soundfile)
RUN apt-get update && apt-get install -y --no-install-recommends \
    espeak-ng \
    ffmpeg \
    libsndfile1 \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python deps first (cached layer — rebuild only when requirements.txt changes)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir asyncpg greenlet psycopg2-binary

# Copy application code
COPY . .

# Write entrypoint script inline (avoids ../scripts cross-context COPY issue)
RUN cat > /docker-init.sh << 'INITEOF'
#!/bin/bash
set -e

echo "=== English Tutor Backend ==="

# Wait for database to be ready
echo "Waiting for database..."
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
" && { echo "Database is ready"; break; } || sleep 2

  if [ $i -eq 30 ]; then
    echo "Database not ready after 60 seconds. Exiting."
    exit 1
  fi
done

# Seed curriculum data (idempotent)
echo "Running database setup and seeding..."
python3 /app/scripts/setup_db.py 2>&1 || {
  echo "setup_db.py had issues (non-fatal) — continuing startup"
}

# Start the FastAPI server
echo "Starting FastAPI on 0.0.0.0:8000..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
INITEOF

RUN chmod +x /docker-init.sh

EXPOSE 8000

# Health check for docker compose depends_on
HEALTHCHECK --interval=10s --timeout=5s --start-period=30s --retries=5 \
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["/docker-init.sh"]
