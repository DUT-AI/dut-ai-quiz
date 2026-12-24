FROM python:3.13-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY server.py worker.py schema.py documents.py web.py index.html ./apps/document_import/
USER 65534:65534
CMD ["python", "-m", "apps.document_import.server"]
