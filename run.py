import sys

import uvicorn

from app.core.config import settings

if __name__ == "__main__":
    try:
        uvicorn.run("app.main:app", host="0.0.0.0", port=settings.PORT, reload=True, log_level="info")
    except Exception:
        sys.exit(1)
