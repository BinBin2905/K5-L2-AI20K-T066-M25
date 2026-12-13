FROM python:3.13-slim
WORKDIR /srv
RUN pip install --no-cache-dir fastapi==0.165.2 uvicorn==0.55.0 python-multipart==0.0.34 pillow==13.0.0
COPY server.py .
USER 65532:65532
CMD ["python","-B","server.py"]
