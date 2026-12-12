FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN sed '/^# --- script/,$d' requirements.txt > api.txt && pip install --no-cache-dir -r api.txt
COPY .env.example ./
COPY backend_api/ backend_api/
CMD ["uvicorn","backend_api.main:app","--host","0.0.0.0","--port","8000","--no-proxy-headers"]
