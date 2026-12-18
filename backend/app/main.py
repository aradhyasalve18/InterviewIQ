import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from . import config
from .api import routes_health, routes_interview, routes_resume
from .database.db import init_db
from .nlp.pipeline import get_nlp
from inference import predict_answer

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger("app")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    get_nlp()
    try:
        predict_answer.load_model()          # loaded ONCE here, reused by every request
        log.info("Answer classifier loaded.")
    except predict_answer.ModelNotFoundError as e:
        log.error(str(e))
    yield


app = FastAPI(title="NLP-Based Adaptive Interview Coach", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=config.CORS_ORIGINS, allow_methods=["*"], allow_headers=["*"])


def _err(status, code, message):
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message}})


@app.exception_handler(HTTPException)
async def http_exc(_: Request, e: HTTPException):
    return _err(e.status_code, "http_error", str(e.detail))


@app.exception_handler(RequestValidationError)
async def validation_exc(_: Request, e: RequestValidationError):
    first = e.errors()[0] if e.errors() else {}
    return _err(422, "validation_error", f"Invalid input: {'.'.join(str(x) for x in first.get('loc', [])[1:])} - {first.get('msg', 'check your request')}")


@app.exception_handler(Exception)
async def unhandled(_: Request, e: Exception):
    log.exception("Unhandled error")
    return _err(500, "internal_error", "Something went wrong on the server. Please try again.")


app.include_router(routes_health.router)
app.include_router(routes_resume.router)
app.include_router(routes_interview.router)
