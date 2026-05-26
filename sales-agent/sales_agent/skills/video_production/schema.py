from pydantic import BaseModel


class VideoProductionOutput(BaseModel):
    voiceover_path: str
    narration_path: str
    subtitles_path: str
    video_path: str
    log_path: str
