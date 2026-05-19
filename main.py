"""
Autonomous Self-Learning AI Engineer — Main Entry Point
Starts the monitoring server and (optionally) the training curriculum.
"""
import asyncio
import os
import sys
import argparse
import uvicorn
from pathlib import Path

# Ensure we can import from project root
sys.path.insert(0, str(Path(__file__).parent))

from config import settings
from monitoring.server import create_app
from training.curriculum import curriculum
from monitoring.api.agents import set_orchestrator
from core.events import bus


def boot():
    # Initialize orchestrator with local Ollama LLM (no external API needed)
    from agents.orchestrator import OrchestratorAgent
    orchestrator = OrchestratorAgent()
    set_orchestrator(orchestrator)
    curriculum.set_orchestrator(orchestrator)
    print(f"[AI] Orchestrator ready — model: {settings.ai_model} via Ollama @ {settings.ollama_url}")
    print(f"[AI] Agent ID: {orchestrator.agent_id}")
    return create_app()


def main():
    parser = argparse.ArgumentParser(description="Autonomous AI Engineer")
    parser.add_argument("--host", default=settings.monitor_host)
    parser.add_argument("--port", type=int, default=settings.monitor_port)
    parser.add_argument("--train", action="store_true", help="Start training immediately on boot")
    parser.add_argument("--reload", action="store_true", help="Enable hot-reload (dev mode)")
    args = parser.parse_args()

    # Ensure data dir exists
    Path("data").mkdir(exist_ok=True)

    if args.train:
        # Start training after server is up by setting env variable
        os.environ["AUTO_START_TRAINING"] = "1"

    print(f"""
╔══════════════════════════════════════════════════════╗
║     Autonomous Self-Learning AI Engineer v2.0        ║
║     Monitoring Panel: http://{args.host}:{args.port}          ║
╚══════════════════════════════════════════════════════╝
""")

    if args.reload:
        uvicorn.run(
            "main:_app_factory",
            host=args.host,
            port=args.port,
            reload=True,
            factory=True,
            log_level="info",
        )
    else:
        app = boot()

        async def run():
            # Auto-start training if requested
            if os.environ.get("AUTO_START_TRAINING"):
                asyncio.create_task(curriculum.start())
                print("[Training] Auto-starting curriculum...")

            config = uvicorn.Config(
                app,
                host=args.host,
                port=args.port,
                log_level="info",
                access_log=True,
            )
            server = uvicorn.Server(config)
            await server.serve()

        asyncio.run(run())


def _app_factory():
    """Factory for uvicorn reload mode."""
    return boot()


if __name__ == "__main__":
    main()
