# LifeLine 2.0 Production Container for Render
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies (CPU-optimized PyTorch to fit comfortably in Render 512MB RAM)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source, pre-trained CrisisMMD models, and static frontend
COPY . .

# Seed initial emergency stations, units, shelters, and sample incidents
RUN python -c "from backend.app.database import engine, Base; from backend.app.seeder import seed_database; Base.metadata.create_all(bind=engine); seed_database()"

EXPOSE 8000

# Start production ASGI server listening on Render's assigned $PORT
CMD ["sh", "-c", "uvicorn backend.app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
