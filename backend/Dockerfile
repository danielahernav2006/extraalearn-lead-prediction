FROM python:3.12-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py model.joblib model_config.json ./
RUN useradd --create-home appuser
USER appuser

EXPOSE 7860
CMD ["gunicorn", "--workers", "2", "--bind", "0.0.0.0:7860", "app:app"]
