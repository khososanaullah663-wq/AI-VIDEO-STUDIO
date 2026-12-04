import httpx
from backend.app.config import settings

def provider_status() -> dict:
    return {
        "script": {"available": bool(settings.openai_api_key), "provider": "OpenAI-compatible" if settings.openai_api_key else "Local template", "message": "Configured" if settings.openai_api_key else "Local mock generator active; no API key required."},
        "video": {"available": False, "provider": None, "message": "No video-generation provider configured. Use imported media with local FFmpeg export."},
        "tts": {"available": False, "provider": None, "message": "Use browser speech synthesis or upload audio; no server TTS provider is configured."},
    }

def local_script(topic: str, style: str, length_minutes: int) -> str:
    beats = max(3, min(8, length_minutes * 3))
    sections = [f"# {topic}", f"\nStyle: {style} | Target: {length_minutes} minute(s)", "\n## Opening", f"Set the scene and introduce {topic} with a memorable hook."]
    for index in range(1, beats + 1):
        sections.extend([f"\n## Scene {index}", f"Narration: Explore one useful aspect of {topic}, using a concrete example and a clear visual.", f"Visual: A cinematic, well-lit shot illustrating beat {index}.", "Camera: Gentle push-in; natural movement.", "Duration: 5 seconds"])
    sections.extend(["\n## Closing", f"Summarize the key idea behind {topic} and leave viewers with one clear takeaway."])
    return "\n".join(sections)

async def generate_script(topic: str, style: str, length_minutes: int) -> tuple[str, str]:
    if not settings.openai_api_key:
        return local_script(topic, style, length_minutes), "local-mock"
    url = settings.openai_base_url.rstrip("/") + "/chat/completions"
    headers = {"Authorization": f"Bearer {settings.openai_api_key}"}
    payload = {"model": settings.openai_model, "messages": [{"role": "system", "content": "Write a concise video narration with opening, scene-by-scene visual descriptions, camera directions, durations, and closing. Return only the script."}, {"role": "user", "content": f"Topic: {topic}\nStyle: {style}\nTarget length: {length_minutes} minutes"}], "temperature": 0.7}
    async with httpx.AsyncClient(timeout=45) as client:
        response = await client.post(url, headers=headers, json=payload)
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"], "openai-compatible"
