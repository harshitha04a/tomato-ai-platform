
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.gateway.routes import router as gateway_router
from app.providers.registry import provider_registry
from app.api.eval import router as eval_router
from fastapi.security import HTTPBearer
bearer_scheme = HTTPBearer()

app = FastAPI(
    title="Tomato AI Platform",
    description="An AI-first LLM gateway with intelligent routing and governance.",
    version="0.2.0",
)
app.include_router(gateway_router)
app.include_router(eval_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(gateway_router)


@app.get("/", tags=["Platform"])
async def root():
    return {
        "name": "Tomato AI Platform",
        "version": "0.2.0",
        "status": "running",
    }


@app.get("/health", tags=["Health"])
async def health():
    return {
        "status": "healthy",
        "service": "tomato-api",
    }


@app.get("/api/eval/providers", tags=["Evaluation"])
async def get_providers():
    return {
        "providers": provider_registry.list_providers()
    }
