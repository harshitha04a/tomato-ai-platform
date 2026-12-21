
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="Tomato AI Platform",
    description=(
        "An AI-first LLM gateway with intelligent routing, "
        "governance, semantic caching, evaluations and observability."
    ),
    version="0.1.0",
)

# We will restrict origins when the frontend is deployed.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["Platform"])
async def root():
    return {
        "name": "Tomato AI Platform",
        "version": "0.1.0",
        "status": "running",
        "message": "Welcome to Tomato AI Platform",
    }


@app.get("/health", tags=["Health"])
async def health():
    return {
        "status": "healthy",
        "service": "tomato-api",
    }


@app.get("/api/eval/providers", tags=["Evaluation"])
async def get_providers():
    # These are temporary development adapters.
    # We will register actual provider implementations next.
    return {
        "providers": []
    }
