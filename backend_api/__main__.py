"""Start the local API with the same origin used by Vite."""
from backend_api.m25_env import origin

import uvicorn


if __name__ == "__main__":
    api = origin("VITE_API_URL")
    uvicorn.run("backend_api.main:app", host=api.hostname, port=api.port)
