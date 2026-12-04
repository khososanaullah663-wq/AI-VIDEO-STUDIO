import shutil
from pathlib import Path
from backend.app.config import settings

RATIOS = {"16:9": (1280, 720), "9:16": (720, 1280), "1:1": (1080, 1080)}
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}

def build_command(inputs: list[tuple[Path, float]], output: Path, ratio: str = "16:9") -> list[str]:
    if not inputs:
        raise ValueError("At least one image scene is required for rendering.")
    if ratio not in RATIOS:
        raise ValueError("Unsupported aspect ratio.")
    width, height = RATIOS[ratio]
    command = [settings.ffmpeg_path, "-hide_banner", "-loglevel", "error", "-y"]
    filters = []
    for index, (source, duration) in enumerate(inputs):
        command.extend(["-loop", "1", "-framerate", "30", "-t", str(duration), "-i", str(source)])
        filters.append(f"[{index}:v]scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p[v{index}]")
    joined = "".join(f"[v{index}]" for index in range(len(inputs)))
    filters.append(f"{joined}concat=n={len(inputs)}:v=1:a=0[outv]")
    command.extend(["-filter_complex", ";".join(filters), "-map", "[outv]", "-an", "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output)])
    return command

def ensure_ffmpeg() -> None:
    if not shutil.which(settings.ffmpeg_path) and not Path(settings.ffmpeg_path).is_file():
        raise RuntimeError("FFmpeg is missing. Install FFmpeg and ensure it is available on PATH.")
