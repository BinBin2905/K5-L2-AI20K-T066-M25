# syntax=docker/dockerfile:1
FROM ghcr.io/ggml-org/llama.cpp:server@sha256:5fc51507788384a3ff965ce5a9e970a26e6d2d8a869c10447834c320018f5f2a AS runtime

# The base image provides /app/llama-server as its entrypoint.
CMD ["-m", "/models/qwen.gguf", "-a", "qwen3-1.7b", \
     "--host", "0.0.0.0", "--port", "8080", \
     "-t", "2", "-c", "2048", "-np", "1", "--reasoning-budget", "0", "--no-webui"]

HEALTHCHECK --interval=5s --timeout=4s --start-period=90s --retries=6 \
    CMD ["curl", "-fsS", "http://127.0.0.1:8080/health"]

FROM runtime AS bundled
ADD --chmod=0644 --checksum=sha256:061b54daade076b5d3362dac252678d17da8c68f07560be70818cace6590cb1a \
    https://huggingface.co/Qwen/Qwen3-1.7B-GGUF/resolve/main/Qwen3-1.7B-Q8_0.gguf /models/qwen.gguf
