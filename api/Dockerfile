FROM python:3.12-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app app
COPY migrations migrations
# The API runs as the restricted database login. The `migrate` service of docker-compose.yml applies the
# migrations first, as the owner (R15-BR4; Decision Log 2026-12-09).
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
