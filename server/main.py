import time
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from metrics import router as metrics_router
from display import app as display_app
from logger import logger

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_request_time(request: Request, call_next):

    start_time = time.perf_counter()

    try:
        response = await call_next(request)

        execution_time = time.perf_counter() - start_time

        logger.info(
            f"Method: {request.method} | "
            f"Endpoint: {request.url.path} | "
            f"Status: {response.status_code} | "
            f"Execution time: {execution_time:.4f} seconds"
        )

        return response

    except Exception:
        execution_time = time.perf_counter() - start_time

        logger.exception(
            f"Method: {request.method} | "
            f"Endpoint: {request.url.path} | "
            f"Failed after: {execution_time:.4f} seconds"
        )

        raise


app.include_router(metrics_router)
app.include_router(display_app)
 