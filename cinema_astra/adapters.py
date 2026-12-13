"""Gemini/fal request shapes based on the pinned reference implementation.

Runway and the ChatGPT image tool use the agent handoff, not an invented REST endpoint. Local workers use the same
request/receipt protocol in their own environment. Native clients are reused with retries disabled; this module
never silently substitutes a provider or a model.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
from pathlib import Path
import re
import time
from urllib.parse import urlparse
import wave

from . import transports as G
from .transports import Fal
from .assets import atomic_json, inside
from .fal_video import bind_video, prepare_video
from .routes import FilmError


def inline_parts(response):
    return [p.get("inlineData") or p.get("inline_data") for c in response.get("candidates", [])
            for p in c.get("content", {}).get("parts", []) if p.get("inlineData") or p.get("inline_data")]


class Adapters:
    def __init__(self, root: Path, *, gemini=None, fal=None, sleep=time.sleep, clock=time.monotonic):
        self.root = Path(root)
        self.gemini = gemini or G.Client()
        self.fal = fal or Fal()
        self.sleep, self.clock = sleep, clock

    def check_access(self, route):
        if route.execution != "api":
            return
        if route.provider == "gemini" and not self.gemini.api_key:
            raise FilmError("GEMINI_API_KEY is required in the execution environment")
        if route.provider == "fal" and not self.fal.key:
            raise FilmError("FAL_KEY is required in the execution environment")

    def references(self, job):
        result = []
        for key in job["request"]["references"]:
            asset = job["inputs"][key]
            path = inside(self.root, asset["path"])
            mime = asset["media"].get("mime_type", "audio/wav")
            result.append((key, path.read_bytes(), mime))
        return result

    def save_output(self, request, job, raw, mime, *, usage=None, reported_model=None, amount=None, confirmed=False):
        mime = mime.split(";")[0].lower()
        ext = {"image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp", "video/mp4": ".mp4",
               "video/webm": ".webm", "audio/wav": ".wav", "audio/x-wav": ".wav", "audio/mpeg": ".mp3",
               "audio/flac": ".flac", "audio/ogg": ".ogg"}.get(mime)
        if not ext or not raw:
            raise FilmError(f"Unsupported or empty generated media: {mime}")
        sha = hashlib.sha256(raw).hexdigest()
        target = self.root / "media" / f"{request.id.replace(':', '-')}.{sha[:16]}{ext}"
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            tmp = target.with_suffix(target.suffix + ".tmp")
            tmp.write_bytes(raw)
            tmp.replace(target)
        receipt = {"path": target.relative_to(self.root).as_posix(), "sha256": sha, "amount": amount,
                   "confirmed": confirmed, "reported_model": reported_model, "usage": usage,
                   "fingerprint": job["id"]}
        atomic_json(self.root / "receipts" / f"{job['id']}.json", receipt)
        return receipt

    def submit(self, request, route, job):
        self.check_access(route)
        if route.provider == "fal":
            if request.capability == "image":
                refs = self.references(job)
                urls = [self.fal.upload(raw, mime, f"reference-{i}.png") for i, (_, raw, mime) in enumerate(refs)]
                spec = route.transport
                endpoint = spec["edit"] if urls else spec["t2i"]
                args = {"prompt": request.prompt, **spec["args"]}
                if urls:
                    args["image_urls"] = urls
            elif request.capability == "video":
                prepared = prepare_video(self.root, request, route, job)
                urls = {}
                for field, files in prepared["media_inputs"].items():
                    urls[field] = [self.fal.upload(inside(self.root, f["path"]).read_bytes(),
                                                  f["mime_type"], Path(f["path"]).name) for f in files]
                endpoint, args = prepared["endpoint_id"], bind_video(prepared, urls)
            else:
                raise FilmError("This fal transport supports images and video")
            ticket = self.fal.submit(endpoint, args)
            for key in ("status_url", "response_url"):
                parsed = urlparse(ticket.get(key, ""))
                if parsed.scheme != "https" or parsed.hostname != "queue.fal.run":
                    raise FilmError("fal returned an unexpected queue URL")
            return {"ticket": {"provider": "fal", "id": ticket["request_id"], **ticket}}
        if route.provider != "gemini":
            raise FilmError(f"No standalone API transport for {route.name}; use its declared handoff")
        refs = self.references(job)
        if request.capability == "video":
            inputs = [{"type": "image", "mime_type": mime, "data": base64.b64encode(raw).decode()}
                      for _, raw, mime in refs]
            inputs.append({"type": "text", "text": request.prompt})
            body = {"model": route.native_model, "input": inputs, "background": False, "store": True,
                    "stream": False, "response_format": {"type": "video", "aspect_ratio": "16:9",
                    "duration": f"{request.settings['seconds']:g}s", "resolution": request.settings["resolution"]}}
            response = self.gemini._post(f"{G.BASE}/v1beta/interactions", body, timeout=900).json()
            if not response.get("id"):
                raise FilmError("Video response omitted its durable interaction ID")
            return {"ticket": {"provider": "gemini", "id": response["id"]}}
        parts = []
        if request.capability == "image":
            for key, raw, mime in refs:
                parts.extend([{"text": f"Reference {key}: preserve this identity/style where named."},
                              {"inlineData": {"mimeType": mime, "data": base64.b64encode(raw).decode()}}])
            parts.append({"text": request.prompt})
            config = {"responseModalities": ["TEXT", "IMAGE"],
                      "imageConfig": {"aspectRatio": "16:9", "imageSize": "1K"}}
        elif request.capability == "speech":
            parts.append({"text": request.prompt, "speechMetadata": {"style": request.settings["delivery"]}})
            config = {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {
                "prebuiltVoiceConfig": {"voiceName": request.settings["voice"]}}}}
        elif request.capability == "music":
            parts.append({"text": request.prompt})
            config = None
        else:
            raise FilmError(f"Unsupported Gemini capability {request.capability}")
        body = G.build_body([{"role": "user", "parts": parts}], config)
        streaming = request.capability == "music"
        suffix = "streamGenerateContent?alt=sse" if streaming else "generateContent"
        response = self.gemini._post(f"{G.BASE}/v1beta/models/{route.native_model}:{suffix}", body, stream=streaming)
        if streaming:
            chunks = [json.loads(line[5:].strip()) for line in response.iter_lines(decode_unicode=True)
                      if line and line.startswith("data:") and line[5:].strip() not in ("", "[DONE]")]
        else:
            chunks = [response.json()]
        media = [part for chunk in chunks for part in inline_parts(chunk)]
        if not media:
            raise FilmError("Generation returned no media")
        if not streaming and len(media) != 1:
            raise FilmError("Expected one generated asset; multiple outputs require an explicit selection")
        mime = media[0].get("mimeType") or media[0].get("mime_type") or ""
        if any((p.get("mimeType") or p.get("mime_type") or mime) != mime for p in media):
            raise FilmError("Generated stream changed media format")
        raw = b"".join(base64.b64decode(p["data"], validate=True) for p in media)
        if request.capability == "speech" and not raw.startswith(b"RIFF") and re.search(r"l16|pcm", mime, re.I):
            rate = re.search(r"rate=(\d+)", mime)
            if not rate or len(raw) % 2:
                raise FilmError("Raw speech PCM is missing a sample rate or has an incomplete sample")
            buf = io.BytesIO()
            with wave.open(buf, "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(int(rate.group(1)))
                wav.writeframes(raw)
            raw, mime = buf.getvalue(), "audio/wav"
        usage = next((x["usageMetadata"] for x in reversed(chunks) if x.get("usageMetadata")), None)
        amount = G.price_of(route, usage) if usage else None
        reported = next((x["modelVersion"] for x in chunks if x.get("modelVersion")), None)
        return {"receipt": self.save_output(request, job, raw, mime, usage=usage, reported_model=reported,
                                              amount=amount, confirmed=False)}

    def collect(self, request, route, job):
        ticket = job["ticket"]
        if ticket["provider"] == "fal":
            result = self.fal.wait(ticket, request.id)
            if result is None:
                return None
            if request.capability == "image":
                images = result.get("images") or []
                if len(images) != 1:
                    raise FilmError("fal must return exactly one selected image")
                url = images[0].get("url")
            else:
                url = (result.get("video") or {}).get("url")
            if not url or urlparse(url).scheme != "https":
                raise FilmError("fal result has no HTTPS media URL")
            raw, mime = self.fal.download(url)
            return self.save_output(request, job, raw, mime,
                                    amount=route.estimate(request.settings.get("seconds", 0), len(request.references)),
                                    confirmed=False)
        if ticket.get("provider") != "gemini" or not re.fullmatch(r"[A-Za-z0-9_-]+", ticket["id"]):
            raise FilmError("Invalid Gemini interaction ticket")
        response = self.gemini.http.get(f"{G.BASE}/v1beta/interactions/{ticket['id']}",
                                       headers=self.gemini._headers(), timeout=120, allow_redirects=False)
        if response.status_code != 200:
            raise FilmError(f"Existing interaction lookup failed ({response.status_code}); no resubmission")
        result = response.json()
        video = G.output_video(result)
        if not video:
            if result.get("status") in ("in_progress", "pending", "queued"):
                return None
            raise FilmError(f"Interaction ended without video: {result.get('status')}")
        mime = video.get("mime_type") or video.get("mimeType") or "video/mp4"
        if video.get("data"):
            raw = base64.b64decode(video["data"], validate=True)
        else:
            uri = video.get("uri", "")
            parsed = urlparse(uri)
            if parsed.scheme != "https" or not parsed.hostname:
                raise FilmError("Generated video has no HTTPS download URL")
            # Only send the Gemini credential to its own API; signed storage URLs authenticate themselves.
            headers = self.gemini._headers() if parsed.hostname == "generativelanguage.googleapis.com" else {}
            response = self.gemini.http.get(uri, headers=headers, timeout=300, allow_redirects=not bool(headers))
            if response.status_code != 200:
                raise FilmError("Generated video download failed; resume the existing job")
            raw = response.content
        usage = result.get("usage")
        amount = G.price_of(route, usage) if usage else None
        return self.save_output(request, job, raw, mime, usage=usage, amount=amount,
                                reported_model=result.get("model"), confirmed=False)
