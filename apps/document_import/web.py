import logging
from pathlib import Path
from tempfile import NamedTemporaryFile

from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse
from starlette.routing import Route

from .documents import INPUT_DIR, MAX_BYTES, MIME_TYPES
from .worker import submit


async def index(request: Request) -> FileResponse:
    return FileResponse(Path(__file__).with_name("index.html"), media_type="text/html")


async def extract(request: Request) -> JSONResponse:
    # A browser on another origin cannot set this header without a CORS preflight.
    if request.headers.get("x-quiz-upload") != "1":
        return JSONResponse(
            {"error": "Hãy tải tài liệu từ trang xem trước."}, status_code=403
        )
    suffix = request.query_params.get("type", "").lower()
    if suffix not in MIME_TYPES:
        return JSONResponse(
            {"error": "Hãy chọn file PDF, DOCX, PNG hoặc JPEG."}, status_code=415
        )
    path = None
    try:
        with NamedTemporaryFile(dir=INPUT_DIR, suffix=suffix, delete=False) as target:
            path = Path(target.name)
            async for chunk in request.stream():
                if target.tell() + len(chunk) > MAX_BYTES:
                    return JSONResponse(
                        {"error": "File vượt quá 10 MiB."}, status_code=413
                    )
                target.write(chunk)
            if not target.tell():
                return JSONResponse({"error": "File đã chọn rỗng."}, status_code=400)
        result = await submit(path.name)
        return JSONResponse(result, headers={"Cache-Control": "no-store"})
    except TimeoutError:
        return JSONResponse(
            {"error": "Đã hết thời gian chờ worker. Hãy thử lại."}, status_code=504
        )
    except RuntimeError as exc:
        if "503 UNAVAILABLE" in str(exc):
            return JSONResponse(
                {"error": "Gemini đang bận. Hãy thử lại sau ít phút."}, status_code=503
            )
        logging.getLogger(__name__).exception("Extraction job failed")
        return JSONResponse(
            {"error": "Worker chưa trích xuất được tài liệu. Hãy thử lại."},
            status_code=502,
        )
    except Exception:
        logging.getLogger(__name__).exception("Document preview failed")
        return JSONResponse(
            {"error": "Trích xuất thất bại. Hãy kiểm tra tài liệu và thử lại."},
            status_code=502,
        )
    finally:
        if path is not None:
            path.unlink(missing_ok=True)


app = Starlette(
    routes=[Route("/", index), Route("/extract", extract, methods=["POST"])],
    middleware=[
        Middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "document-preview"])
    ],
)
