from fastapi import APIRouter
from training.curriculum import curriculum

router = APIRouter(prefix="/api/training", tags=["training"])


@router.get("/progress")
async def get_progress():
    return curriculum.get_progress()


@router.get("/topics")
async def get_topics():
    return {"topics": curriculum.get_all_topics()}


@router.post("/start")
async def start_training():
    await curriculum.start()
    return {"status": "started"}


@router.post("/pause")
async def pause_training():
    await curriculum.pause()
    return {"status": "paused"}


@router.post("/resume")
async def resume_training():
    await curriculum.resume()
    return {"status": "resumed"}


@router.post("/stop")
async def stop_training():
    await curriculum.stop()
    return {"status": "stopped"}


@router.post("/skip/{index}")
async def skip_topic(index: int):
    curriculum.skip_topic(index)
    return {"status": "skipped", "index": index}


@router.post("/retry/{index}")
async def retry_topic(index: int):
    curriculum.retry_topic(index)
    return {"status": "retry_scheduled", "index": index}
