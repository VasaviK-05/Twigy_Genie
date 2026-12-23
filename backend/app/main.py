
from fastapi import FastAPI
from .auth import router

app = FastAPI(title="Twiggy Genie Commerce API")

app.include_router(router)


@app.get("/health")
def health():
    return {"status": "ok"}
