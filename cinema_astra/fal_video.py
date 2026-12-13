"""One Seedance request contract for direct API calls and connector handoffs."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess

from .assets import atomic_json, file_hash, inside
from .routes import FilmError


def timed_speech(root: Path, request, job):
    """Condition on the edit's selected voice at its source-clip time, including handles.

    This compressed guide is only a generation input. The editor retains the original
    recordings; conditioning is not proof that a generated mouth follows the guide.
    """
    events = request.settings.get("speech", [])
    if not events:
        return None
    seconds = request.settings["seconds"]
    folder = root / "conditioning" / job["id"]
    target, manifest = folder / "speech.mp3", folder / "speech.json"
    sources = {}
    for event in events:
        key = f"speech:{event['id']}"
        asset = job["inputs"][key]
        path = inside(root, asset["path"])
        if file_hash(path) != asset["sha256"]:
            raise FilmError("Selected speech changed before video conditioning")
        sources[key] = asset["sha256"]
    recipe = {"sources": sources, "events": events, "seconds": seconds, "format": "mp3-48k-mono-24k-v1"}
    if manifest.exists():
        saved = json.loads(manifest.read_text())
        if saved.get("recipe") != recipe or not target.exists() or file_hash(target) != saved.get("sha256"):
            raise FilmError("Saved speech conditioning changed; recover the original input")
        return saved
    folder.mkdir(parents=True, exist_ok=True)
    command, filters = ["ffmpeg", "-v", "error", "-y"], []
    for i, event in enumerate(events):
        path = inside(root, job["inputs"][f"speech:{event['id']}"]["path"])
        command += ["-i", str(path)]
        offset = event["offset"]
        filters.append(f"[{i}:a]aresample=24000,aformat=channel_layouts=mono,"
                       f"atrim=start={max(0, -offset):g},asetpts=PTS-STARTPTS,"
                       f"adelay={max(0, offset)*1000:g}:all=1,apad,atrim=duration={seconds:g}[a{i}]")
    labels = "".join(f"[a{i}]" for i in range(len(events)))
    filters.append(f"{labels}amix=inputs={len(events)}:normalize=0[out]")
    temporary = folder / "speech.tmp.mp3"
    command += ["-filter_complex", ";".join(filters), "-map", "[out]", "-t", str(seconds),
                "-c:a", "libmp3lame", "-b:a", "48k", "-ar", "24000", "-ac", "1", str(temporary)]
    try:
        subprocess.run(command, capture_output=True, check=True, timeout=60)
        temporary.replace(target)
    except subprocess.SubprocessError as e:
        raise FilmError(f"Speech conditioning failed: {type(e).__name__}") from None
    saved = {"path": target.relative_to(root).as_posix(), "mime_type": "audio/mpeg",
             "sha256": file_hash(target), "recipe": recipe}
    atomic_json(manifest, saved)
    return saved


def prepare_video(root: Path, request, route, job):
    """Return native parameters and local media bindings, without fake remote URLs."""
    spec = route.transport
    images = [job["inputs"][key] for key in request.references if key.startswith("image:")]
    speech = [key for key in request.references if key.startswith("speech:")]
    reference_mode = spec.get("audio_image_mode") == "reference"
    if not images or (not reference_mode and len(images) != 1):
        raise FilmError("Selected fal endpoint requires its declared image reference count")
    if speech and not reference_mode:
        raise FilmError("Selected fal endpoint does not accept speech references")
    if request.settings["resolution"] != spec["args"]["resolution"]:
        raise FilmError("Video resolution differs from the configured fal route")
    params = {"prompt": request.prompt, "duration": str(int(request.settings["seconds"])), **spec["args"]}
    bindings = {spec["frame"]: [{"path": a["path"], "sha256": a["sha256"],
                               "mime_type": a["media"]["mime_type"]} for a in images]}
    if reference_mode:
        params["aspect_ratio"] = request.settings["aspect_ratio"]
        params["prompt"] = ("Use @Image1 as the scene, character and composition reference. "
                            "Additional images, if supplied, are identity references.\n" + request.prompt)
        guide = timed_speech(root, request, job)
        params["generate_audio"] = bool(guide)
        if guide:
            bindings["audio_urls"] = [guide]
            params["prompt"] += ("\n@Audio1 is the complete timed Mandarin performance guide, including silence. "
                                 "Synchronize the visible speaker's mouth to its words and timing. Preserve the "
                                 "voice and pauses; do not translate or invent dialogue. During the guide's "
                                 "silence, keep the mouth at rest. No music, narration or additional speakers.")
    return {"endpoint_id": spec["endpoint"], "input": params, "media_inputs": bindings}


def bind_video(prepared, urls):
    if set(urls) != set(prepared["media_inputs"]):
        raise FilmError("fal media bindings do not match the prepared request")
    result = dict(prepared["input"])
    for field, files in prepared["media_inputs"].items():
        values = urls[field]
        if len(values) != len(files) or not all(isinstance(v, str) and v for v in values):
            raise FilmError("fal media bindings are incomplete")
        result[field] = values if field.endswith("_urls") else values[0]
    return result
