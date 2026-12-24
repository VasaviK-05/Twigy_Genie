from contextlib import asynccontextmanager

from fastapi import FastAPI

from .auth import router as auth_router
from .catalogue import router as catalogue_router
from .cart_routes import router as cart_router
from .order_routes import router as order_router
from .mcp_server import mcp


@asynccontextmanager
async def lifespan(app: FastAPI):

    async with mcp.session_manager.run():
        yield


app = FastAPI(
    title="Twiggy Genie Commerce API",
    lifespan=lifespan
)

app.include_router(auth_router)
app.include_router(catalogue_router)
app.include_router(cart_router)
app.include_router(order_router)


@app.get("/health")
def health():
    return {"status": "ok"}


app.mount("/", mcp.streamable_http_app())