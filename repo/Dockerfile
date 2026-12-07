# Container for Google Cloud Run (or any Docker host).
FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# Cloud Run sends requests to $PORT (8080 by default); app.py reads it.
ENV PORT=8080
CMD ["python", "app.py"]
