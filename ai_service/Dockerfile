FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY backend/requirements.txt /app/backend/requirements.txt
COPY ai_service/requirements-ai.txt /app/ai_service/requirements-ai.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt -r /app/ai_service/requirements-ai.txt
COPY ai_service /app/ai_service
EXPOSE 8100
CMD ["uvicorn", "ai_service.api:app", "--host", "0.0.0.0", "--port", "8100"]
