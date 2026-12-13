"""Four capability routes backed by Cinema Astra's model catalog.

An agent route is a durable handoff, not an undocumented standalone API. Prices are estimates in their native
unit. A missing price is unknown, never zero. This module performs no network calls and imports no GPU libraries.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
import math
from pathlib import Path
import tomllib

CAPABILITIES = ("image", "video", "speech", "music")
DEFAULTS = {
    "image": "chatgpt:built-in-image",
    "video": "gemini:gemini-omni-1.2-flash",
    "speech": "gemini:gemini-3.8-flash-tts",
    "music": "gemini:lyria-3-clip-preview",
}
FIELDS = {"image": "image_model", "video": "clip_model", "speech": "speech_model", "music": "music_model"}


class FilmError(ValueError):
    pass


@dataclass(frozen=True)
class Route:
    name: str
    capability: str
    execution: str
    native_model: str
    unit: str
    max_refs: int = 0
    min_seconds: float = 0
    max_seconds: float = 0
    reference_audio: bool = False
    base: float | None = None
    per_second: float | None = None
    per_reference: float = 0
    price_is_estimate: bool = True
    evidence_date: str = ""
    evidence_source: str = ""
    transport: dict = field(default_factory=dict)

    @property
    def provider(self):
        return self.name.split(":", 1)[0]

    def estimate(self, seconds: float = 0, references: int = 0) -> float | None:
        if self.base is None and self.per_second is None:
            return None
        return round((self.base or 0) + (self.per_second or 0) * seconds + self.per_reference * references, 6)

    def validate(self, *, seconds=0, references=0, audio=False):
        if references > self.max_refs:
            raise FilmError(f"{self.name} takes at most {self.max_refs} references; got {references}")
        if self.max_seconds and not self.min_seconds <= seconds <= self.max_seconds:
            raise FilmError(f"{self.name} requires {self.min_seconds:g}–{self.max_seconds:g} seconds; got {seconds}")
        if audio and not self.reference_audio:
            raise FilmError(f"{self.name} has no verified selected-audio synchronization path")


def catalog() -> dict[str, Route]:
    out = {}
    with Path(__file__).with_name("models.toml").open("rb") as f:
        data = tomllib.load(f)
    if set(data) != {"routes"}:
        raise FilmError("models.toml must contain only routes")
    allowed = set(Route.__dataclass_fields__) - {"name"}
    for name, raw in data["routes"].items():
        if not isinstance(raw, dict) or set(raw) - allowed:
            raise FilmError(f"invalid route settings for {name}")
        try:
            route = Route(name=name, **raw)
        except TypeError as e:
            raise FilmError(f"invalid route {name}: {e}") from None
        if name.count(":") != 1 or route.capability not in CAPABILITIES or route.execution not in ("api", "agent", "local"):
            raise FilmError(f"invalid route identity/capability/execution: {name}")
        if not route.native_model or not route.unit or not isinstance(route.reference_audio, bool):
            raise FilmError(f"invalid route model/unit/audio setting: {name}")
        for key in ("max_refs", "min_seconds", "max_seconds", "base", "per_second", "per_reference"):
            value = getattr(route, key)
            if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float))
                                      or not math.isfinite(value) or value < 0):
                raise FilmError(f"{name}: {key} must be a finite nonnegative number")
        if not isinstance(route.max_refs, int) or route.min_seconds > route.max_seconds:
            raise FilmError(f"{name}: invalid reference/duration limits")
        out[name] = route
    return out


def resolve(name: str | None, capability: str) -> Route:
    if capability not in CAPABILITIES:
        raise FilmError(f"unknown capability {capability}")
    name = DEFAULTS[capability] if name is None else name
    if not isinstance(name, str) or name.count(":") != 1:
        raise FilmError("Use an explicit provider:model route")
    route = catalog().get(name)
    if not route or route.capability != capability:
        raise FilmError(f"{name!r} is not a registered {capability} route")
    return route


def describe() -> list[dict]:
    return [asdict(r) for r in catalog().values()]
