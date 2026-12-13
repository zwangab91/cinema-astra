"""Validate an editorial film plan and turn it into four typed asset requests.

The picture edit is independent of speech. No missing dialogue is invented; no supplied line is rewritten.
Generation inputs exclude placement-only changes, so moving a cue does not remake its audio.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace
import hashlib
import json
import math
from pathlib import Path
import re
from datetime import date

from .routes import FIELDS, FilmError, Route, resolve

STYLE = ("Photorealistic cinematic CGI with physically credible skin, linen, wood, stone and water. "
         "Tang-inspired Chinese costume and architecture. Motivated cinematic lighting; restrained natural acting. "
         "Maintain the approved faces, costume, props and spatial continuity. No captions or written text in the image.")
PROFILE_VERSION = "cinematic_photoreal/v1"
ID = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,63}$")


def number(value, label, *, minimum=0):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < minimum:
        raise FilmError(f"{label} must be a finite number >= {minimum}")
    return value


def fields(obj, allowed, required, label):
    if not isinstance(obj, dict):
        raise FilmError(f"{label} must be an object")
    extra, missing = set(obj) - set(allowed.split()), set(required.split()) - set(obj)
    if extra or missing:
        raise FilmError(f"{label}: unknown {sorted(extra)}, missing {sorted(missing)}")


def text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise FilmError(f"{label} must be nonempty text")
    return value


def indexed(rows, label):
    if not isinstance(rows, list):
        raise FilmError(f"{label} must be a list")
    result = {}
    for row in rows:
        key = row.get("id") if isinstance(row, dict) else None
        if not isinstance(key, str) or not ID.fullmatch(key) or key in result:
            raise FilmError(f"{label}: invalid or duplicate id {key!r}")
        result[key] = row
    return result


def digest(value) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode()).hexdigest()


@dataclass(frozen=True)
class AssetRequest:
    id: str
    route: str
    prompt: str
    references: tuple[str, ...] = ()
    take: int = 1
    settings: dict = field(default_factory=dict)
    route_version: str = ""

    @property
    def capability(self):
        return self.id.split(":", 1)[0]

    def fingerprint(self, assets: dict) -> str:
        refs = []
        for key in self.references:
            if key not in assets or not assets[key].get("sha256"):
                raise FilmError(f"{self.id}: reference {key} is not accepted")
            refs.append({"id": key, "sha256": assets[key]["sha256"]})
        return digest({"request": asdict(self), "references": refs, "profile_version": PROFILE_VERSION})

    def timing_key(self, assets: dict) -> str:
        """Compare old floating-point offsets without rewriting their original fingerprints."""
        settings = {**self.settings, "speech": [
            {**line, "offset": round(line["offset"], 9)}
            for line in self.settings.get("speech", [])]}
        return replace(self, settings=settings).fingerprint(assets)


@dataclass(frozen=True)
class ImageRequest(AssetRequest):
    pass


@dataclass(frozen=True)
class VideoRequest(AssetRequest):
    pass


@dataclass(frozen=True)
class SpeechRequest(AssetRequest):
    pass


@dataclass(frozen=True)
class MusicRequest(AssetRequest):
    pass


@dataclass
class Plan:
    data: dict
    requests: list[AssetRequest]
    routes: dict[str, Route]
    source: Path | None = None

    @property
    def duration(self):
        return sum(s["duration"] for s in self.data["shots"])

    @property
    def sources(self):
        return self.data.get("source_assets", [])

    def estimate(self) -> dict:
        totals, unpriced, items = {}, [], []
        for request in self.requests:
            route = self.routes[request.route]
            seconds = request.settings.get("seconds", 0)
            price = route.estimate(seconds, sum(x.startswith("image:") for x in request.references))
            items.append({"id": request.id, "route": route.name, "unit": route.unit, "estimate": price,
                          "execution": route.execution, "seconds": seconds, "price_is_estimate": route.price_is_estimate})
            if price is None:
                unpriced.append(request.id)
            else:
                totals[route.unit] = round(totals.get(route.unit, 0) + price, 6)
        return {"duration_seconds": self.duration, "asset_count": len(items), "totals": totals,
                "unpriced": unpriced, "items": items,
                "budget_usd": self.data.get("budget_usd"), "budgets": self.data.get("budgets", {}),
                "production_approved": self.data.get("production_approved", False)}


def load(path: str | Path) -> Plan:
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise FilmError(f"Cannot read film plan: {e}") from None
    result = validate(data)
    result.source = path.resolve()
    return result


def validate(data: dict) -> Plan:
    fields(data, "kind story_mode schema_version id title native_title language execution_mode visual_style "
           "image_model clip_model speech_model music_model budget_usd budgets minutes production_approved "
           "characters scenes images shots speech music sound titles delivery prices export source_assets",
           "kind story_mode schema_version id title characters scenes images shots", "film")
    if data["kind"] != "cinema_astra" or data["story_mode"] != "dramatic_film" or type(data["schema_version"]) is not int or data["schema_version"] != 1:
        raise FilmError("Expected kind=cinema_astra, story_mode=dramatic_film, schema_version=1")
    if not isinstance(data["id"], str) or not ID.fullmatch(data["id"]):
        raise FilmError("film id must be a safe identifier")
    text(data["title"], "title")
    for key in ("native_title", "language"):
        if key in data:
            text(data[key], key)
    if data.get("execution_mode", "agent-assisted") not in ("agent-assisted", "unattended"):
        raise FilmError("execution_mode must be agent-assisted or unattended")
    if data.get("visual_style", "cinematic_photoreal") != "cinematic_photoreal":
        raise FilmError("This dramatic profile is cinematic_photoreal")
    for key in ("production_approved", "export"):
        if key in data and not isinstance(data[key], bool):
            raise FilmError(f"{key} must be boolean")
    for key in ("budget_usd", "minutes"):
        if key in data:
            number(data[key], key)
    budgets = data.get("budgets", {})
    if not isinstance(budgets, dict) or set(budgets) - {"gemini_usd", "fal_usd", "runway_credits",
                                                     "chatgpt_image_requests", "local_compute_seconds"}:
        raise FilmError("budgets must use explicit supported native units")
    for key, value in budgets.items():
        number(value, f"budgets.{key}")
    delivery = data.get("delivery", {"width": 1920, "height": 1080, "fps": 24})
    fields(delivery, "width height fps", "width height fps", "delivery")
    for key in ("width", "height", "fps"):
        number(delivery[key], f"delivery.{key}", minimum=1)
        if not isinstance(delivery[key], int):
            raise FilmError(f"delivery.{key} must be an integer")
    if delivery["width"] % 2 or delivery["height"] % 2 or delivery["fps"] > 60:
        raise FilmError("delivery requires even dimensions and fps <= 60")
    if delivery["width"] * 9 != delivery["height"] * 16:
        raise FilmError("The initial cinematic profile requires 16:9 delivery")

    characters = indexed(data["characters"], "characters")
    scenes = indexed(data["scenes"], "scenes")
    images = indexed(data["images"], "images")
    shots = indexed(data["shots"], "shots")
    speech = indexed(data.get("speech", []), "speech")
    music = indexed(data.get("music", []), "music")
    sound = indexed(data.get("sound", []), "sound")
    titles = indexed(data.get("titles", []), "titles")
    sources = indexed(data.get("source_assets", []), "source_assets")
    if set(sources) & set(images):
        raise FilmError("Source and generated image IDs must be distinct")
    image_ids = set(images) | set(sources)
    for row in sources.values():
        fields(row, "id path sha256 provenance", "id path sha256 provenance", "source asset")
        text(row["path"], "source path")
        text(row["provenance"], "source provenance")
        if not isinstance(row["sha256"], str) or not re.fullmatch(r"[0-9a-f]{64}", row["sha256"]):
            raise FilmError("Source asset requires a pinned SHA256")
    if not shots or not scenes:
        raise FilmError("At least one scene and shot are required")
    requests, routes = [], {}
    prices = data.get("prices", {})
    if not isinstance(prices, dict):
        raise FilmError("prices must be route-specific dated quotes")

    def routed(capability, row):
        route = resolve(row.get("model", data.get(FIELDS[capability])), capability)
        if route.name in prices:
            quote = prices[route.name]
            fields(quote, "base per_second per_reference source checked_at", "source checked_at", "price quote")
            text(quote["source"], "quote source")
            if not isinstance(quote["checked_at"], str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", quote["checked_at"]):
                raise FilmError("quote checked_at must be YYYY-MM-DD")
            try:
                date.fromisoformat(quote["checked_at"])
            except ValueError:
                raise FilmError("quote checked_at is not a calendar date") from None
            values = {k: number(quote[k], f"quote.{k}") for k in ("base", "per_second", "per_reference") if k in quote}
            if not {"base", "per_second"}.intersection(values):
                raise FilmError("quote requires base or per_second")
            route = replace(route, base=values.get("base"), per_second=values.get("per_second"),
                            per_reference=values.get("per_reference", 0), evidence_date=quote["checked_at"],
                            evidence_source=quote["source"])
        routes[route.name] = route
        return route

    def take(row):
        value = row.get("take", 1)
        if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 4:
            raise FilmError("take must be 1–4; changing it creates an explicit retained attempt")
        return value

    def refs(row):
        ids = row.get("references", [])
        if not isinstance(ids, list) or any(not isinstance(x, str) for x in ids) or len(ids) != len(set(ids)) or any(x not in image_ids for x in ids):
            raise FilmError(f"{row['id']}: references must name distinct images")
        return tuple(f"image:{x}" for x in ids)

    for row in characters.values():
        fields(row, "id name description voice", "id name description voice", "character")
        for key in ("name", "description", "voice"):
            text(row[key], f"character {row['id']}.{key}")
    for row in scenes.values():
        fields(row, "id location time objective turn", "id location time objective turn", "scene")
        for key in ("location", "time", "objective", "turn"):
            text(row[key], f"scene {row['id']}.{key}")
    for row in images.values():
        fields(row, "id prompt references model take", "id prompt", "image")
        route, references = routed("image", row), refs(row)
        route.validate(references=len(references))
        requests.append(ImageRequest(f"image:{row['id']}", route.name, f"{STYLE}\n{text(row['prompt'], 'image prompt')}",
                                     references, take(row), {"aspect_ratio": "16:9", "image_size": "1K"}))

    cursor = 0
    previous_shots = set()
    for row in shots.values():
        fields(row, "id scene_id duration source_seconds source_in frame action framing camera references "
               "visible_speech continuity_in continuity_out model take source_shot", "id scene_id duration frame action framing camera",
               "shot")
        duration = number(row["duration"], "shot.duration", minimum=0.001)
        if abs(duration * delivery["fps"] - round(duration * delivery["fps"])) > 1e-6:
            raise FilmError(f"{row['id']}: shot duration must fall on delivery frames")
        if not isinstance(row["scene_id"], str) or not isinstance(row["frame"], str) or row["scene_id"] not in scenes or row["frame"] not in image_ids:
            raise FilmError(f"{row['id']}: unknown scene or first frame")
        source_in = number(row.get("source_in", 0), "source_in")
        seconds = number(row.get("source_seconds", duration + source_in), "source_seconds", minimum=0.001)
        if seconds + 1e-6 < source_in + duration:
            raise FilmError(f"{row['id']}: source is shorter than the edit plus its in-point")
        visible = row.get("visible_speech", [])
        if not isinstance(visible, list) or any(not isinstance(x, str) for x in visible) or len(visible) != len(set(visible)) or any(x not in speech for x in visible):
            raise FilmError(f"{row['id']}: visible_speech must name distinct speech events")
        if "source_shot" in row:
            source_id = row["source_shot"]
            if not isinstance(source_id, str) or source_id not in previous_shots or "source_shot" in shots[source_id]:
                raise FilmError(f"{row['id']}: source_shot must name an earlier generated shot directly")
            original = shots[source_id]
            source_length = original.get("source_seconds", original["duration"] + original.get("source_in", 0))
            if row["frame"] != original["frame"] or seconds != source_length:
                raise FilmError(f"{row['id']}: reused footage must retain its source frame and source length")
            if visible or any(key in row for key in ("model", "take", "references")):
                raise FilmError(f"{row['id']}: reused footage cannot request new generation or visible dialogue")
            for key in ("action", "framing", "camera", "continuity_in", "continuity_out"):
                if key in row:
                    text(row[key], key)
            previous_shots.add(row["id"])
            cursor += duration
            continue
        image_refs = (f"image:{row['frame']}",) + refs(row)
        if len(set(image_refs)) != len(image_refs):
            raise FilmError(f"{row['id']}: first frame must not be repeated as a reference")
        route = routed("video", row)
        route.validate(seconds=seconds, references=len(image_refs), audio=bool(visible))
        if not float(seconds).is_integer():
            raise FilmError(f"{row['id']}: the configured video adapters require whole source seconds")
        for line in visible:
            at = number(speech[line].get("at"), f"{line}.at")
            slot = number(speech[line].get("slot"), f"{line}.slot", minimum=0.001)
            if not at < cursor + duration or at + slot <= cursor:
                raise FilmError(f"{row['id']}: visible speech {line} does not overlap this shot")
        settings = {"seconds": seconds, "aspect_ratio": "16:9", "resolution": "720p",
                    "source_in": source_in, "used_seconds": duration,
                    "speech": [{"id": x, "offset": round(speech[x]["at"] - cursor + source_in, 9),
                                "slot": speech[x]["slot"]} for x in visible]}
        settings["image_mode"] = ("reference" if route.transport.get("frame") == "image_urls" else
                                  route.transport.get("audio_image_mode", "start_frame") if visible else "start_frame")
        for key in ("continuity_in", "continuity_out"):
            if key in row:
                text(row[key], key)
        prompt = "\n".join([STYLE, text(row["framing"], "framing"), text(row["camera"], "camera"),
                            text(row["action"], "action"), row.get("continuity_in", ""), row.get("continuity_out", "")])
        requests.append(VideoRequest(f"video:{row['id']}", route.name, prompt,
                                     image_refs + tuple(f"speech:{x}" for x in visible), take(row), settings))
        previous_shots.add(row["id"])
        cursor += duration
    for row in speech.values():
        fields(row, "id speaker text caption at slot delivery pronunciation model take", "id speaker text caption at slot delivery",
               "speech")
        if not isinstance(row["speaker"], str) or row["speaker"] not in characters:
            raise FilmError(f"{row['id']}: unknown speaker")
        original = text(row["text"], "spoken text")
        text(row["caption"], "English caption")
        direction = text(row["delivery"], "delivery")
        pronounced = original
        guide = row.get("pronunciation", {})
        if not isinstance(guide, dict) or any(not isinstance(k, str) or not k or not isinstance(v, str) or not v for k,v in guide.items()):
            raise FilmError("pronunciation must map written strings to spoken strings")
        for written, spoken in guide.items():
            pronounced = pronounced.replace(written, spoken)
        route = routed("speech", row)
        requests.append(SpeechRequest(f"speech:{row['id']}", route.name, pronounced, (), take(row),
                                      {"voice": characters[row["speaker"]]["voice"], "delivery": direction,
                                       "language": data.get("language", "zh"), "original_text": original}))
    for row in music.values():
        fields(row, "id prompt at duration source_seconds source_in gain_db fade_in fade_out model take",
               "id prompt at duration source_seconds", "music")
        route = routed("music", row)
        seconds = number(row["source_seconds"], "music.source_seconds", minimum=0.001)
        route.validate(seconds=seconds)
        requests.append(MusicRequest(f"music:{row['id']}", route.name, text(row["prompt"], "music prompt"),
                                     (), take(row), {"seconds": seconds}))
    for row in sound.values():
        fields(row, "id path at duration source_in gain_db fade_in fade_out license track", "id path at duration license", "sound")
        text(row["path"], "sound.path")
        text(row["license"], "sound.license")
        if row.get("track", "effects") not in ("effects", "ambience"):
            raise FilmError("sound.track must be effects or ambience")
    for row in titles.values():
        fields(row, "id text caption at duration", "id text caption at duration", "title")
        text(row["text"], "title.text")
        text(row["caption"], "title.caption")
    for group, duration_key in ((speech, "slot"), (music, "duration"), (sound, "duration"), (titles, "duration")):
        for row in group.values():
            at, duration = number(row["at"], "at"), number(row[duration_key], duration_key, minimum=0.001)
            if at + duration > cursor + 1e-6:
                raise FilmError(f"{row['id']}: event extends past the {cursor:g}s edit")
            for key in ("source_in", "fade_in", "fade_out"):
                if key in row:
                    number(row[key], key)
            if row.get("fade_in", 0) + row.get("fade_out", 0) > duration:
                raise FilmError(f"{row['id']}: fades exceed event duration")
            if "gain_db" in row:
                gain = row["gain_db"]
                if isinstance(gain, bool) or not isinstance(gain, (int, float)) or not math.isfinite(gain) or not -96 <= gain <= 12:
                    raise FilmError("gain_db must be between -96 and 12")
            if "source_seconds" in row and row.get("source_in", 0) + duration > row["source_seconds"] + 1e-6:
                raise FilmError(f"{row['id']}: source audio is shorter than its requested use")
    unknown_quotes = set(prices) - set(routes)
    if unknown_quotes:
        raise FilmError(f"Unused or misspelled price routes: {sorted(unknown_quotes)}")
    for key in FIELDS.values():
        if key in data:
            resolve(data[key], next(cap for cap, field_name in FIELDS.items() if field_name == key))
    # Price changes do not regenerate media; model/transport changes do.
    requests = [replace(r, route_version=digest({k: v for k, v in asdict(routes[r.route]).items()
                if k not in {"base", "per_second", "per_reference", "unit", "evidence_date", "evidence_source", "price_is_estimate"}}))
                for r in requests]
    by_id = {r.id: r for r in requests}
    ordered, visiting, done = [], set(), set()

    def visit(key):
        if key in visiting:
            raise FilmError(f"Reference cycle at {key}")
        if key in done:
            return
        visiting.add(key)
        for ref in by_id[key].references:
            if ref.removeprefix("image:") in sources:
                continue
            if ref not in by_id:
                raise FilmError(f"Unknown reference {ref}")
            visit(ref)
        visiting.remove(key)
        done.add(key)
        ordered.append(by_id[key])
    for key in by_id:
        visit(key)
    return Plan(data, ordered, routes)
