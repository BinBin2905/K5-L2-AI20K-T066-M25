from fastapi import APIRouter, Request

from api.schemas import ModelInfo, ModelsResponse

router = APIRouter(tags=["models"])


@router.get("/models", response_model=ModelsResponse)
def list_models(request: Request) -> ModelsResponse:
    settings = request.app.state.settings
    models: list[ModelInfo] = []
    if settings.models_dir.exists():
        for pt in sorted(settings.models_dir.glob("*.pt")):
            if not pt.is_file() or "rtdetr" not in pt.stem.lower():
                continue
            size_mb = round(pt.stat().st_size / (1024 * 1024), 2)
            models.append(ModelInfo(name=pt.name, size_mb=size_mb, type="rtdetr"))
    return ModelsResponse(models=models)
