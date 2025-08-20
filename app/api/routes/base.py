from fastapi import APIRouter, Path, status
from fastapi.responses import JSONResponse
from starlette.responses import FileResponse, Response

router = APIRouter()


@router.get("/", response_class=JSONResponse)
async def index():
    return JSONResponse(
        {
            "service": "secure-share",
            "status": "ok",
        }
    )


@router.get("/favicon.ico", include_in_schema=False)
async def favicon():
    path = Path("app/static/favicon.ico")
    if not path.exists():
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    return FileResponse(path)
