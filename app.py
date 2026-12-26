"""Entry point: routes and error handling. Run with: uvicorn app:app --reload"""
from typing import Literal

from fastapi import APIRouter, FastAPI, File, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

import config
import core
from logging_config import configure_logging, get_logger

configure_logging()
logger = get_logger(__name__)

Language = Literal["en-IN", "hi-IN", "ta-IN", "te-IN", "kn-IN", "ml-IN",
                   "mr-IN", "bn-IN", "gu-IN", "pa-IN", "od-IN"]


class TextRequest(BaseModel):
    text: str = Field(min_length=1, max_length=config.MAX_TEXT_CHARS)
    target_language: Language = "en-IN"


def success(data: dict) -> dict:
    return {"success": True, "message": "Request completed successfully", "data": data}


def failure(status: int, code: str, details: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={
        "success": False,
        "message": "Unable to process request",
        "error": {"code": code, "details": details},
    })


router = APIRouter()


# Plain "def" lets FastAPI run these slow network calls in a thread pool.
@router.post("/analyze")
def analyze(body: TextRequest):
    result = core.analyze_contract(body.text)
    if body.target_language != "en-IN":
        result["translated_summary"] = core.translate(result["overall_summary"], body.target_language)
    return success(result)


@router.post("/translate")
def translate(body: TextRequest):
    return success({"translated_text": core.translate(body.text, body.target_language)})


@router.post("/tts")
def tts(body: TextRequest):
    audio = core.text_to_speech(body.text, body.target_language)
    return success({"audio_base64": audio, "mime_type": "audio/wav"})


@router.post("/upload")
def upload(file: UploadFile = File(...)):
    data = file.file.read(config.MAX_FILE_SIZE + 1)
    if len(data) > config.MAX_FILE_SIZE:
        return failure(413, "FILE_TOO_LARGE", "Maximum size is 10 MB")
    if not data.startswith(b"%PDF"):
        return failure(400, "INVALID_PDF", "Only PDF files are accepted")
    text, method = core.extract_pdf_text(data)
    result = core.analyze_contract(text)
    result["extraction_method"] = method
    return success(result)


app = FastAPI(title="Legal Contract Intelligence API", version="3.0.0")
app.add_middleware(CORSMiddleware, allow_origins=config.ALLOWED_ORIGINS,
                   allow_methods=["*"], allow_headers=["*"])


@app.exception_handler(core.ServiceError)
def service_error(request: Request, error: core.ServiceError):
    logger.warning("%s: %s", error.code, error.message)
    return failure(error.status, error.code, error.message)


@app.exception_handler(RequestValidationError)
def validation_error(request: Request, error: RequestValidationError):
    first = error.errors()[0]
    field = ".".join(str(part) for part in first["loc"])
    return failure(422, "VALIDATION_ERROR", f"{field}: {first['msg']}")


@app.get("/")
@app.get("/health")
def health():
    return success({"status": "ok"})


app.include_router(router, prefix="/api/v1")
app.include_router(router, prefix="/api", include_in_schema=False)  # used by the current page