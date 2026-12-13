"""Content-addressed originals and measured media metadata; no silent placeholder acceptance."""
from __future__ import annotations

from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from .routes import FilmError


def atomic_json(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(value, f, ensure_ascii=False, indent=2, allow_nan=False)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def file_hash(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def inside(root: Path, relative: str) -> Path:
    path = (root / relative).resolve()
    if path == root.resolve() or not path.is_relative_to(root.resolve()):
        raise FilmError(f"Asset path is outside the project: {relative}")
    return path


def validate_processing(root: Path, source: Path, steps, *, original=None) -> list:
    """Verify a retained finishing chain; receipts describe work, they never execute it."""
    if steps is None:
        steps = []
    if not isinstance(steps, list):
        raise FilmError("processing must be a list of finishing steps")
    final_hash = file_hash(source)
    previous = file_hash(inside(root, original)) if original else None
    if not steps:
        if previous and previous != final_hash:
            raise FilmError("A changed review file requires its processing chain")
        return []
    required = {"operation", "tool", "input_path", "input_sha256", "output_path", "output_sha256"}
    allowed = required | {"endpoint_id", "provider_job_id", "references"}

    def checked_file(path, sha):
        if not isinstance(path, str) or not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{64}", sha):
            raise FilmError("Processing media requires a project path and SHA256")
        if file_hash(inside(root, path)) != sha:
            raise FilmError("Processing media changed from its recorded SHA256")

    for step in steps:
        if not isinstance(step, dict) or set(step) - allowed or required - set(step):
            raise FilmError("Invalid processing step fields")
        for field in ("operation", "tool", "endpoint_id", "provider_job_id"):
            if field in step and (not isinstance(step[field], str) or not step[field].strip()):
                raise FilmError(f"processing.{field} must be nonempty text")
        checked_file(step["input_path"], step["input_sha256"])
        checked_file(step["output_path"], step["output_sha256"])
        if previous and step["input_sha256"] != previous:
            raise FilmError("Processing chain does not continue the retained source")
        references = step.get("references", [])
        if not isinstance(references, list):
            raise FilmError("processing.references must be a list")
        for ref in references:
            if not isinstance(ref, dict) or set(ref) != {"path", "sha256"}:
                raise FilmError("Processing references require path and sha256")
            checked_file(ref["path"], ref["sha256"])
        previous = step["output_sha256"]
    if previous != final_hash:
        raise FilmError("Processing chain does not end at the imported file")
    return json.loads(json.dumps(steps))


@contextmanager
def project_lock(root: Path):
    root.mkdir(parents=True, exist_ok=True)
    with (root / ".cinema-astra.lock").open("w") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise FilmError("Another operation holds this film's lock") from None
        yield


def probe(path: Path, capability: str) -> dict:
    if not path.is_file() or path.stat().st_size == 0:
        raise FilmError(f"Missing or empty media: {path.name}")
    if capability == "image":
        from PIL import Image
        try:
            with Image.open(path) as im:
                width, height, fmt = im.width, im.height, im.format
                im.verify()
            if width < 16 or height < 16 or fmt not in ("PNG", "JPEG", "WEBP"):
                raise ValueError("expected a PNG/JPEG/WebP image >=16px")
        except Exception as e:
            raise FilmError(f"Invalid image {path.name}: {e}") from None
        return {"width": width, "height": height, "format": fmt.lower(),
                "mime_type": "image/jpeg" if fmt == "JPEG" else f"image/{fmt.lower()}"}
    command = ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)]
    try:
        result = subprocess.run(command, capture_output=True, text=True, check=True, timeout=60)
        info = json.loads(result.stdout)
        kind = "video" if capability == "video" else "audio"
        stream = next(s for s in info["streams"] if s.get("codec_type") == kind)
        duration = float(stream.get("duration") or info["format"]["duration"])
        if not 0 < duration < 86400:
            raise ValueError("invalid media duration")
        meta = {"duration": duration, "codec": stream.get("codec_name"), "format": info["format"]["format_name"]}
        if kind == "video":
            num, den = stream["avg_frame_rate"].split("/")
            meta.update(width=int(stream["width"]), height=int(stream["height"]), fps=float(num)/float(den),
                        has_audio=any(s.get("codec_type") == "audio" for s in info["streams"]))
        else:
            meta.update(sample_rate=int(stream["sample_rate"]), channels=int(stream["channels"]))
        return meta
    except (subprocess.SubprocessError, ValueError, KeyError, StopIteration, ZeroDivisionError) as e:
        raise FilmError(f"Cannot validate {capability} media {path.name}: {type(e).__name__}") from None


def accept_file(root: Path, source: Path, request, fingerprint: str, *, reported_model=None,
                reported_revision=None, source_job_id=None, synced_audio_hashes=None) -> dict:
    """Measure before copying; content-addressed paths retain every original take."""
    meta = probe(source, request.capability)
    if request.capability == "video":
        needed = request.settings["source_in"] + request.settings["used_seconds"]
        if meta["duration"] + 1/60 < needed:
            raise FilmError(f"{request.id}: {meta['duration']:.3f}s clip cannot supply {needed:.3f}s")
    sha = file_hash(source)
    if request.capability == "image":
        ext = {"png": ".png", "jpeg": ".jpg", "webp": ".webp"}[meta["format"]]
    else:
        # Keep the original container, irrespective of any misleading filename extension.
        fmt = meta["format"]
        ext = {"wav": ".wav", "mp3": ".mp3", "flac": ".flac", "ogg": ".ogg"}.get(fmt)
        ext = ext or (".webm" if "webm" in fmt else ".mp4" if "mp4" in fmt else ".mka")
    relative = f"media/{request.id.replace(':', '-')}.{sha[:16]}{ext}"
    target = inside(root, relative)
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        fd, tmp = tempfile.mkstemp(prefix=".asset-", dir=target.parent)
        os.close(fd)
        try:
            shutil.copyfile(source, tmp)
            if file_hash(Path(tmp)) != sha:
                raise FilmError("Imported media changed while it was copied")
            os.replace(tmp, target)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
    elif file_hash(target) != sha:
        raise FilmError("Content-addressed asset path contains different bytes")
    return {"id": request.id, "path": relative, "sha256": sha, "fingerprint": fingerprint,
            "requested_route": request.route, "reported_model": reported_model,
            "reported_revision": reported_revision, "source_job_id": source_job_id,
            "requested_settings": request.settings,
            "effective_settings": {k: meta[k] for k in ("width", "height", "fps", "duration", "sample_rate", "channels") if k in meta},
            "media": meta, "synced_audio_hashes": synced_audio_hashes or {}}


def source_assets(root: Path, plan) -> dict:
    """Bind existing, hash-pinned reference images without a paid generation or false receipt."""
    from .plan import ImageRequest, digest
    assets = {}
    for row in plan.sources:
        source = Path(row["path"])
        if not source.is_absolute():
            if plan.source is None:
                raise FilmError("Relative source assets require a plan file")
            source = plan.source.parent / source
        if not source.is_file() or file_hash(source) != row["sha256"]:
            raise FilmError(f"Source {row['id']} is missing or differs from its pinned SHA256")
        request = ImageRequest(f"image:{row['id']}", "import:reference", row["provenance"])
        asset = accept_file(root, source, request, digest(row))
        asset["provenance"] = row["provenance"]
        assets[request.id] = asset
    return assets
