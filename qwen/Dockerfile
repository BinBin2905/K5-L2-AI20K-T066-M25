FROM ghcr.io/ggml-org/llama.cpp:server@sha256:5fc51507788384a3ff965ce5a9e970a26e6d2d8a869c10447834c320018f5f2a

# The base image provides /app/llama-server as its entrypoint.
CMD ["-m", "/models/qwen.gguf", "-a", "qwen3-1.7b", \
     "--host", "0.0.0.0", "--port", "8080", \
     "-t", "2", "-c", "2048", "-np", "1", "--reasoning-budget", "0", "--no-webui"]

HEALTHCHECK --interval=5s --timeout=4s --start-period=90s --retries=6 \
    CMD ["curl", "-fsS", "http://127.0.0.1:8080/health"]
