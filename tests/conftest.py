import copy
from io import BytesIO
import subprocess
import wave

from PIL import Image
import pytest

from cinema_astra.adapters import Adapters
from cinema_astra.assets import file_hash


@pytest.fixture
def film():
    return {"kind": "cinema_astra", "story_mode": "dramatic_film", "schema_version": 1,
            "id": "fixture", "title": "Fixture", "language": "zh",
            "image_model": "gemini:gemini-nano-banana-2.1", "production_approved": True,
            "budgets": {"gemini_usd": 10, "fal_usd": 10, "chatgpt_image_requests": 10, "runway_credits": 10},
            "budget_usd": 15, "delivery": {"width": 320, "height": 180, "fps": 24},
            "characters": [{"id": "li", "name": "李白", "description": "A traveler", "voice": "Charon"}],
            "scenes": [{"id": "S01", "location": "inn", "time": "night", "objective": "leave", "turn": "stay"}],
            "images": [{"id": "frame", "prompt": "A traveler listens."}],
            "shots": [{"id": "T01", "scene_id": "S01", "duration": 2, "source_seconds": 4,
                       "frame": "frame", "framing": "medium", "camera": "locked", "action": "He listens."}],
            "speech": [], "music": [], "sound": []}


@pytest.fixture(scope="session")
def media(tmp_path_factory):
    root = tmp_path_factory.mktemp("media")
    picture = root / "reference.png"
    Image.new("RGB", (320, 180), (40, 60, 80)).save(picture)
    audio = root / "voice.wav"
    with wave.open(str(audio), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(24000)
        wav.writeframes(b"\x00\x00" * 24000)
    video = root / "moving.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=320x180:r=24",
                    "-t", "4", "-c:v", "libx264", "-threads", "1", "-pix_fmt", "yuv420p", str(video)], check=True)
    return {"image": picture, "speech": audio, "video": video}


class FakeAdapters:
    def __init__(self, root, media):
        self.root, self.media, self.calls = root, media, []
        self.fail = False
        self.crash_after_receipt = False
        self.pending = False

    def check_access(self, route):
        pass

    def submit(self, request, route, job):
        self.calls.append(request.id)
        if self.fail:
            raise TimeoutError("Accepted remotely, connection lost")
        if request.capability == "video":
            return {"ticket": {"id": "fixture-job", "provider": "gemini"}}
        path = self.media[request.capability]
        mime = "image/png" if request.capability == "image" else "audio/wav"
        receipt = Adapters.save_output(self, request, job, path.read_bytes(), mime)
        if self.crash_after_receipt:
            raise RuntimeError("Process stopped after download")
        return {"receipt": receipt}

    def collect(self, request, route, job):
        if self.pending:
            return None
        return Adapters.save_output(self, request, job, self.media["video"].read_bytes(), "video/mp4")


@pytest.fixture
def fake(tmp_path, media):
    return FakeAdapters(tmp_path, media)
