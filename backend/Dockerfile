# Hugging Face Spaces (Docker SDK) expects the app to listen on port 7860.
FROM python:3.11-slim

WORKDIR /app

# System deps for PyMuPDF (fitz)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

# Qdrant embedded mode writes here when QDRANT_URL is blank.
# HF Spaces persists /data if you attach persistent storage; otherwise
# this resets on restart, which is fine for a demo / portfolio deployment.
ENV QDRANT_LOCAL_PATH=/app/qdrant_data
RUN mkdir -p /app/qdrant_data

EXPOSE 7860

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "7860"]
