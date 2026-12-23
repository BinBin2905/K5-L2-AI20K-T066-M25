FROM docker:29-cli AS cli
FROM python:3.13-slim
WORKDIR /app
COPY --from=cli /usr/local/bin/docker /usr/local/bin/docker
COPY requirements.txt .
RUN sed '/^# --- script/,$d' requirements.txt > manager.txt && grep '^pillow==' requirements.txt >> manager.txt && pip install --no-cache-dir -r manager.txt
COPY landing/31.jpg landing/31.jpg
COPY image_manager/ image_manager/
COPY examples/custom_model_api/server.py examples/custom_model_api/
CMD ["uvicorn","image_manager.main:app","--host","0.0.0.0","--port","9010","--no-access-log"]
