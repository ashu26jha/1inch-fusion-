import asyncio
import logging
from fastapi import FastAPI
from contextlib import asynccontextmanager

# from ..common.db import init_db
# from ..common.settings import settings
from api.routes import router

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting Resolver Service...")

    # Initialize database
    # await init_db()

    # Start resolver service
    # resolver_task = asyncio.create_task(resolver_service.start())

    try:
        yield
    finally:
        # Shutdown
        logger.info("Shutting down Resolver Service...")
        # await resolver_service.stop()
        # resolver_task.cancel()
        # try:
            # await resolver_task
        # except asyncio.CancelledError:
        #     pass


def create_app() -> FastAPI:
    app = FastAPI(
        title="1inch Fusion+ Resolver Service",
        description="Resolver service for cross-chain atomic swaps",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.include_router(router)

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
