from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .auth import router as auth_router
from .catalogue import router as catalogue_router
from .cart_routes import router as cart_router
from .order_routes import router as order_router
from .genie_routes import router as genie_router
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
app.include_router(genie_router)


@app.get("/health")
def health():
    return {"status": "ok"}


FRONTEND_DIR = (
    Path(__file__).resolve().parents[2]
    / "frontend"
    / "dist"
)

if (FRONTEND_DIR / "index.html").exists():

    app.mount(
        "/assets",
        StaticFiles(directory=FRONTEND_DIR / "assets"),
        name="frontend_assets"
    )

    @app.get("/", include_in_schema=False)
    def frontend():
        return FileResponse(
            FRONTEND_DIR / "index.html"
        )


app.mount("/", mcp.streamable_http_app())