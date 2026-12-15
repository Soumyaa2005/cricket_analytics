from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from metrics import router as metrics_router
from display import app as display_app
 
app = FastAPI()
 
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
 
app.include_router(metrics_router)
app.include_router(display_app)
 