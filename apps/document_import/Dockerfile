FROM python:3.13-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY apps/document_import/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY core/question_text.py ./core/
COPY apps/document_import/*.py apps/document_import/index.html ./apps/document_import/
USER 65534:65534
CMD ["python", "-m", "apps.document_import.server"]
