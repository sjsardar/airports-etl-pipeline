FROM python:3.12-slim
LABEL org.opencontainers.image.source="https://github.com/sjsardar/airports-etl-pipeline"
LABEL org.opencontainers.image.licenses="MIT"
WORKDIR /app
ENV PYTHONPATH=/app/src PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src/ src/
COPY tests/ tests/
COPY data/ data/
COPY expected/ expected/
CMD ["python", "-m", "etl.pipeline"]
