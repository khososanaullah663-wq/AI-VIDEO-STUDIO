from pydantic import BaseModel, ConfigDict, Field

class ProjectIn(BaseModel):
    title: str = Field(default="Untitled project", min_length=1, max_length=160)
    topic: str = Field(default="", max_length=5000)
    format: str = Field(default="youtube", max_length=32)
    aspect_ratio: str = Field(default="16:9", pattern=r"^(16:9|9:16|1:1)$")
class ProjectOut(ProjectIn):
    id: int
    model_config = ConfigDict(from_attributes=True)
class SceneIn(BaseModel):
    position: int = Field(default=0, ge=0)
    title: str = Field(default="New scene", min_length=1, max_length=160)
    narration: str = Field(default="", max_length=12000)
    visual_description: str = Field(default="", max_length=4000)
    camera_direction: str = Field(default="", max_length=2000)
    duration: float = Field(default=5, ge=0.5, le=300)
    overlay: str = Field(default="", max_length=240)
    transition: str = Field(default="cut", pattern=r"^(cut|fade|dissolve)$")
    media_path: str | None = Field(default=None, max_length=500)
class SceneOut(SceneIn):
    id: int
    project_id: int
    model_config = ConfigDict(from_attributes=True)
class ScriptIn(BaseModel):
    title: str = Field(default="Draft script", max_length=160)
    content: str = Field(default="", max_length=30000)
class GenerateIn(BaseModel):
    topic: str = Field(min_length=2, max_length=2000)
    style: str = Field(default="cinematic", max_length=100)
    length_minutes: int = Field(default=1, ge=1, le=30)
class RenderIn(BaseModel):
    aspect_ratio: str = Field(default="16:9", pattern=r"^(16:9|9:16|1:1)$")
