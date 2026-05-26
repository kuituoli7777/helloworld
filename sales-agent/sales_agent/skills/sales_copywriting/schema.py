from pydantic import BaseModel


class ScriptSegment(BaseModel):
    section: str
    estimated_seconds: int
    voiceover: str
    visual_suggestion: str
    slide_hint: str


class CopywritingOutput(BaseModel):
    article_path: str
    video_script_path: str
    compliance_notes_path: str
