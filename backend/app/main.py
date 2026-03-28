from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routers import upload_router
from .routers import forecast_router
from .routers import churn_router
from .routers import inventory_router
from .routers import price_router
from .routers import analytics_router
from .routers import chatbot_router
from .routers import evaluation_router
from .routers import auth_router

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "http://localhost:8501",
        "http://127.0.0.1:8501",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"message": "AI Agent Backend Running!"}

@app.get("/health")
def health_check():
    return {"status": "ok"}

app.include_router(auth_router.router)
app.include_router(forecast_router.router)
app.include_router(churn_router.router)
app.include_router(inventory_router.router)
app.include_router(price_router.router)
app.include_router(analytics_router.router)
app.include_router(upload_router.router)
app.include_router(chatbot_router.router)
app.include_router(evaluation_router.router)