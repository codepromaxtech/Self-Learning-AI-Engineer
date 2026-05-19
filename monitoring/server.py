import asyncio
from pathlib import Path
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager

from database import init_db
from core.events import bus
from monitoring.websocket import ws_manager, forward_events_to_ws
from monitoring.api.training import router as training_router
from monitoring.api.agents import router as agents_router
from monitoring.api.audit import router as audit_router
from monitoring.api.resources import router as resources_router
from monitoring.api.journal import router as journal_router

UI_DIR = Path(__file__).parent.parent / "ui"


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize database
    await init_db()

    # Start event dispatcher (broadcasts events to WebSocket clients)
    dispatch_task = asyncio.create_task(forward_events_to_ws())

    await bus.emit("system.startup", {
        "message": "Autonomous AI Engineer System started",
        "ui_url": "http://localhost:8080",
    })

    yield

    dispatch_task.cancel()
    await bus.emit("system.shutdown", {"message": "System shutting down"})


def create_app() -> FastAPI:
    app = FastAPI(
        title="Autonomous AI Engineer",
        description="Self-Learning AI Engineering System — Monitoring Panel",
        version="2.0.0",
        lifespan=lifespan,
    )

    # REST API routes
    app.include_router(training_router)
    app.include_router(agents_router)
    app.include_router(audit_router)
    app.include_router(resources_router)
    app.include_router(journal_router)

    # WebSocket endpoint for real-time monitoring
    @app.websocket("/ws")
    async def websocket_endpoint(ws: WebSocket):
        await ws_manager.connect(ws)
        await ws.send_json({
            "type": "connected",
            "payload": {
                "message": "Connected to Autonomous AI Engineer monitoring stream",
                "connections": ws_manager.count,
            },
        })

        # Send current state snapshot
        from training.curriculum import curriculum
        await ws.send_json({
            "type": "snapshot",
            "payload": {
                "training": curriculum.get_progress(),
                "topics": curriculum.get_all_topics(),
                "recent_events": bus.get_recent(20),
            },
        })

        try:
            while True:
                data = await ws.receive_text()
                # Handle ping/pong or client messages
                if data == "ping":
                    await ws.send_json({"type": "pong"})
        except WebSocketDisconnect:
            ws_manager.disconnect(ws)

    # Health check
    @app.get("/health")
    async def health():
        from training.curriculum import curriculum
        return {
            "status": "healthy",
            "ws_connections": ws_manager.count,
            "training": curriculum.get_progress(),
        }

    # Serve UI
    if UI_DIR.exists():
        @app.get("/")
        async def index():
            return FileResponse(UI_DIR / "index.html")

        app.mount("/static", StaticFiles(directory=str(UI_DIR)), name="static")

    return app
