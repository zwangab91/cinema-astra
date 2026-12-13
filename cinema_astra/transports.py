"""Small HTTP clients. Generation POSTs are never retried automatically."""
from __future__ import annotations

import base64
import os
from urllib.parse import urlparse

import requests

from .routes import FilmError

BASE = "https://generativelanguage.googleapis.com"


def response_json(response, label):
    if response.status_code >= 400:
        raise FilmError(f"{label}: HTTP {response.status_code}; reconcile the existing attempt before retrying")
    try:
        return response.json()
    except ValueError:
        raise FilmError(f"{label}: invalid JSON response") from None


class Client:
    def __init__(self, api_key=None, session=None):
        self.api_key = api_key if api_key is not None else os.environ.get("GEMINI_API_KEY", "")
        self.http = session or requests.Session()

    def _headers(self):
        if not self.api_key:
            raise FilmError("GEMINI_API_KEY is required")
        return {"x-goog-api-key": self.api_key, "Content-Type": "application/json"}

    def _post(self, url, body, *, timeout=600, stream=False):
        # Redirects on credential-bearing requests must be inspected rather than followed blindly.
        result = self.http.post(url, json=body, headers=self._headers(), timeout=timeout,
                                stream=stream, allow_redirects=False)
        if result.status_code != 200:
            raise FilmError(f"Gemini submission returned HTTP {result.status_code}; no automatic resubmission")
        return result


class Fal:
    def __init__(self, key=None, session=None):
        self.key = key if key is not None else os.environ.get("FAL_KEY", "")
        self.http = session or requests.Session()

    def _headers(self):
        if not self.key:
            raise FilmError("FAL_KEY is required")
        return {"Authorization": f"Key {self.key}", "Accept": "application/json"}

    def upload(self, raw, mime, name):
        # The documented fal inputs accept data URIs; no additional storage service is required.
        return f"data:{mime};base64,{base64.b64encode(raw).decode()}"

    def submit(self, endpoint, args):
        response = self.http.post(f"https://queue.fal.run/{endpoint}", json=args,
                                 headers=self._headers(), timeout=120, allow_redirects=False)
        return response_json(response, "fal submit")

    def wait(self, ticket, label):
        for key in ("status_url", "response_url"):
            parsed = urlparse(ticket.get(key, ""))
            if parsed.scheme != "https" or parsed.hostname != "queue.fal.run":
                raise FilmError("fal ticket must use its HTTPS queue host")
        response = self.http.get(ticket["status_url"], headers=self._headers(), timeout=60, allow_redirects=False)
        status = response_json(response, "fal status")
        if status.get("status") in ("IN_QUEUE", "IN_PROGRESS"):
            return None
        if status.get("status") != "COMPLETED" or status.get("error"):
            raise FilmError(f"fal job {label} did not complete successfully; reconcile its ticket")
        return response_json(self.http.get(ticket["response_url"], headers=self._headers(), timeout=120,
                                           allow_redirects=False), "fal result")

    def download(self, url):
        if urlparse(url).scheme != "https":
            raise FilmError("Media download requires HTTPS")
        response = self.http.get(url, timeout=300)
        if response.status_code != 200:
            raise FilmError("Media download failed; retain and resume the existing job")
        return response.content, response.headers.get("Content-Type", "video/mp4").split(";")[0]


def build_body(contents, config):
    body = {"contents": contents}
    if config is not None:
        body["generationConfig"] = config
    return body


def output_video(value):
    if isinstance(value, dict):
        for key in ("output_video", "outputVideo"):
            if isinstance(value.get(key), dict):
                return value[key]
        if value.get("type") == "video" and (value.get("data") or value.get("uri")):
            return value
        for child in value.values():
            found = output_video(child)
            if found:
                return found
    elif isinstance(value, list):
        for child in value:
            found = output_video(child)
            if found:
                return found
    return None


def price_of(route, usage):
    """Calculate an estimate from reported usage, never label this an invoiced charge."""
    p = route.transport.get("prices")
    if not p:
        return None
    if "total_input_tokens" in usage:
        special = sum(x.get("tokens", 0) for x in usage.get("output_tokens_by_modality", []) if x.get("modality") == "video")
        tin = usage.get("total_input_tokens", 0)
        tout = usage.get("total_output_tokens", 0) - special + usage.get("total_thought_tokens", 0)
        special_price = p.get("video_output", 0)
    else:
        special = sum(x.get("tokenCount", 0) for x in usage.get("candidatesTokensDetails", []) or [] if x.get("modality") == "IMAGE")
        tin = usage.get("promptTokenCount", 0)
        tout = usage.get("candidatesTokenCount", 0) - special + usage.get("thoughtsTokenCount", 0)
        special_price = p.get("image_output", 0)
    return round((tin*p["input"] + max(0, tout)*p["output"] + special*special_price) / 1e6, 8)
