from fastapi import APIRouter, Request

from api.schemas import ModelInfo, ModelsResponse

router = APIRouter(tags=["models"])


@router.get("/models", response_model=ModelsResponse)
def list_models(request: Request) -> ModelsResponse:
    settings = request.app.state.settings
    models: list[ModelInfo] = []
    model_files = []
    if settings.models_dir.exists():
        model_files.extend(settings.models_dir.glob("*.pt"))
    prelabel_models = settings.project_root.parent / "yolo26m_prelabel"
    bundled_yolo26m = prelabel_models / "yolo26m.pt"
    if bundled_yolo26m.is_file():
        model_files.append(bundled_yolo26m)

    files_by_name = {}
    for model_file in model_files:
        if model_file.is_file():
            files_by_name.setdefault(model_file.name, model_file)

    for pt in sorted(files_by_name.values()):
        size_mb = round(pt.stat().st_size / (1024 * 1024), 2)
        model_type = "rtdetr" if "rtdetr" in pt.stem.lower() else "yolo"
        models.append(ModelInfo(name=pt.name, size_mb=size_mb, type=model_type))
    return ModelsResponse(models=models)
