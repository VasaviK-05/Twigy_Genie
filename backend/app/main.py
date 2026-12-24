from fastapi import FastAPI

from .auth import router as auth_router
from .catalogue import router as catalogue_router
from .cart_routes import router as cart_router
from .order_routes import router as order_router

app = FastAPI(title="Twiggy Genie Commerce API")

app.include_router(auth_router)
app.include_router(catalogue_router)
app.include_router(cart_router)
app.include_router(order_router)


@app.get("/health")
def health():
    return {"status": "ok"}