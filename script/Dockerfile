FROM python:3.13-slim
ARG TORCH_VARIANT=cpu
ARG TORCH_INDEX_BASE=https://download.pytorch.org/whl
WORKDIR /app
ENV PYTHONUNBUFFERED=1 YOLO_CONFIG_DIR=/tmp/ultralytics
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN sed -i 's/\r$//' requirements.txt && sed -e '/^# --- backend_api/,/^# --- script/d' -e '/^# --- Tests/,$d' -e 's/+cu124$//' requirements.txt > worker.txt && \
    if [ "$TORCH_VARIANT" = cpu ]; then sed -i 's/^onnxruntime-gpu/onnxruntime/' worker.txt; fi && \
    pip install --no-cache-dir --index-url "$TORCH_INDEX_BASE/$TORCH_VARIANT" $(grep -E '^torch(vision)?==' worker.txt)
RUN pip install --no-cache-dir -r worker.txt && pip check
# The private YOLO API shares this image and accepts multipart PNG uploads.
RUN pip install --no-cache-dir $(grep '^python-multipart==' requirements.txt)
COPY script/ script/
CMD ["python","script/worker_api.py","--host","0.0.0.0"]
