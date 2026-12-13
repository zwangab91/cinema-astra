"""Durable requests and native-unit reservations for a single locked film project.

Persist submitting before network I/O. An interrupted/ambiguous submission never automatically resubmits.
Known remote tickets can be polled on resume. All callers hold the project lock (one writer per project).
"""
from __future__ import annotations

from dataclasses import asdict
import json
from pathlib import Path
import time

from .assets import accept_file, atomic_json, file_hash, inside, source_assets, validate_processing
from .plan import AssetRequest, Plan, digest, number
from .routes import FilmError


class FilmLedger:
    """One spend.json, including USD charges, credit charges and explicitly named usage limits."""

    def __init__(self, root: Path, plan: Plan):
        self.path = root / "spend.json"
        self.budget_usd = plan.data.get("budget_usd")
        self.limits = plan.data.get("budgets", {})
        try:
            self.records = json.loads(self.path.read_text()) if self.path.exists() else []
            if not isinstance(self.records, list):
                raise ValueError("not a list")
            for record in self.records:
                if not isinstance(record, dict) or not record.get("unit") or not record.get("attempt_id"):
                    raise ValueError("malformed record")
                number(record["amount"], "recorded amount")
        except (ValueError, KeyError) as e:
            raise FilmError(f"Corrupt spend ledger; refusing to assume zero spend: {e}") from None

    def save(self):
        atomic_json(self.path, self.records)

    def totals(self):
        totals = {}
        for record in self.records:
            unit, value = record["unit"], record["amount"]
            totals[unit] = round(totals.get(unit, 0) + value, 6)
        return totals

    def reserve(self, request: AssetRequest, route, attempt_id: str):
        price = route.estimate(request.settings.get("seconds", 0),
                               sum(x.startswith("image:") for x in request.references))
        if price is None:
            raise FilmError(f"{route.name}: a dated price quote is required before submission")
        cap = self.limits.get(route.unit)
        if cap is None:
            raise FilmError(f"Missing budget for {route.unit}")
        if self.totals().get(route.unit, 0) + price > cap + 1e-9:
            raise FilmError(f"{request.id} would exceed the {route.unit} budget ({cap:g})")
        usd = price if route.unit in ("gemini_usd", "fal_usd") else 0
        if self.record_for(attempt_id):
            raise FilmError("Duplicate spend reservation")
        total_usd = sum(self.totals().get(unit, 0) for unit in ("gemini_usd", "fal_usd"))
        if self.budget_usd is not None and total_usd + usd > self.budget_usd + 1e-9:
            raise FilmError(f"{request.id} would exceed the combined USD budget")
        record = {"route": route.name, "request_id": request.id, "unit": route.unit, "amount": price,
                  "attempt_id": attempt_id, "state": "reserved", "price_is_estimate": route.price_is_estimate,
                  "evidence_date": route.evidence_date, "evidence_source": route.evidence_source,
                  "confirmed": False}
        self.records.append(record)
        self.save()
        return record

    def record_for(self, attempt_id):
        return next((r for r in self.records if r.get("attempt_id") == attempt_id), None)

    def finish(self, attempt_id, amount=None, *, confirmed=False, state="accepted"):
        record = self.record_for(attempt_id)
        if record is None:
            raise FilmError("Missing reservation for accepted generation")
        update = {"state": state}
        if confirmed and amount is None:
            raise FilmError("Confirmed billing requires the actual charged amount")
        if amount is not None:
            number(amount, "charged amount")
            update.update(amount=amount)
        if confirmed:
            update["price_is_estimate"] = False
            update["confirmed"] = True
        record.update(update)
        self.save()
        return record


class Attempts:
    def __init__(self, root: str | Path, plan: Plan):
        self.root, self.plan = Path(root), plan
        self.path = self.root / "attempts.json"
        try:
            self.jobs = json.loads(self.path.read_text()) if self.path.exists() else {}
        except ValueError:
            raise FilmError("Corrupt attempt journal; refusing to assume no previous jobs") from None
        if not isinstance(self.jobs, dict) or any(not isinstance(v, dict) or v.get("id") != k or
               v.get("state") not in {"submitting", "outcome_unknown", "failed", "waiting_for_asset", "running", "succeeded"}
               for k, v in self.jobs.items()):
            raise FilmError("Corrupt attempt journal; refusing to assume no previous jobs")
        self.ledger = FilmLedger(self.root, plan)

    def save(self):
        atomic_json(self.path, self.jobs)

    def find_attempt(self, request: AssetRequest, assets: dict):
        """Reuse pre-normalization jobs while retaining their receipts, IDs and spend entries."""
        exact = self.jobs.get(request.fingerprint(assets))
        if exact or request.capability != "video" or not request.settings.get("speech"):
            return exact
        target = request.timing_key(assets)
        matches = []
        for job in self.jobs.values():
            if job["request"]["id"] != request.id:
                continue
            previous = AssetRequest(**job["request"])
            if previous.timing_key(job["inputs"]) == target:
                if previous.fingerprint(job["inputs"]) != job["id"]:
                    raise FilmError("Original job inputs no longer match its fingerprint")
                matches.append(job)
        if len(matches) > 1:
            raise FilmError(f"{request.id}: multiple equivalent legacy attempts; reconcile before reuse")
        return matches[0] if matches else None

    def accepted(self) -> dict:
        """Only recursively current, intact assets are reusable; old attempts stay in the journal."""
        assets = source_assets(self.root, self.plan)
        for request in self.plan.requests:
            if any(ref not in assets for ref in request.references):
                continue
            job = self.find_attempt(request, assets)
            if not job or job.get("state") != "succeeded":
                continue
            asset = job.get("asset") or {}
            if asset.get("fingerprint") != job["id"] or asset.get("requested_route") != request.route:
                raise FilmError(f"Corrupt accepted asset metadata for {request.id}")
            path = inside(self.root, asset["path"])
            if not path.is_file() or file_hash(path) != asset["sha256"]:
                raise FilmError(f"{request.id}: accepted file missing/changed; recover it, do not regenerate automatically")
            assets[request.id] = asset
        return assets

    def prepare(self) -> list[dict]:
        assets, result = self.accepted(), []
        for request in self.plan.requests:
            missing = [ref for ref in request.references if ref not in assets]
            if request.id in assets:
                continue
            route = self.plan.routes[request.route]
            existing = None if missing else self.find_attempt(request, assets)
            result.append({"request": asdict(request), "capability": request.capability,
                           "fingerprint": None if missing else existing["id"] if existing else request.fingerprint(assets),
                           "execution": route.execution, "unit": route.unit,
                           "estimate": route.estimate(request.settings.get("seconds", 0),
                                                       sum(x.startswith("image:") for x in request.references)),
                           "blocked_by": missing,
                           "references": [assets[x] for x in request.references if x in assets]})
        return result

    def begin(self, request: AssetRequest, *, execution=None) -> dict:
        assets = self.accepted()
        fingerprint = request.fingerprint(assets)
        existing = self.find_attempt(request, assets)
        if existing:
            if existing["state"] in ("submitting", "outcome_unknown"):
                raise FilmError(f"{request.id}: previous submission outcome unknown; reconcile it before another take")
            if existing["state"] == "failed":
                raise FilmError(f"{request.id}: previous attempt failed; an explicit new take is required")
            return existing
        if not self.plan.data.get("production_approved", False):
            raise FilmError("Generation is not approved in this plan")
        if any(j["request"]["id"] == request.id and j["state"] in ("submitting", "outcome_unknown", "running")
               for j in self.jobs.values()):
            raise FilmError(f"{request.id}: reconcile the earlier unresolved attempt before starting a new take")
        self.check_performances(assets)
        route = self.plan.routes[request.route]
        if execution not in (None, "api", "agent", "local"):
            raise FilmError("Invalid attempt executor")
        job = {"id": fingerprint, "request": asdict(request), "state": "submitting", "ticket": None,
               "created_at": time.time(), "asset": None,
               "inputs": {key: assets[key] for key in request.references}, "route_spec": asdict(route),
               "execution": execution or route.execution}
        # Intent comes first. A crash before reservation is conservative, not permission to repeat a request.
        self.jobs[fingerprint] = job
        self.save()
        try:
            self.ledger.reserve(request, route, fingerprint)
        except Exception:
            del self.jobs[fingerprint]
            self.save()
            raise
        return job

    def submitted(self, job: dict, ticket: dict):
        if not isinstance(ticket, dict) or not ticket.get("id"):
            raise FilmError("An accepted remote job must have an ID")
        job.update(state="running", ticket=ticket)
        self.save()
        self.ledger.finish(job["id"], state="submitted")

    def waiting(self, job: dict):
        job["state"] = "waiting_for_asset"
        self.save()

    def uncertain(self, job: dict, error: str):
        job.update(state="running" if job.get("ticket") else "outcome_unknown", error=error)
        self.save()

    def complete(self, job: dict, source: Path, *, reported_model=None, reported_revision=None,
                 amount=None, confirmed=False, synced_audio_hashes=None, processing=None):
        request = AssetRequest(**job["request"])
        if job["state"] == "succeeded":
            if file_hash(source) != job["asset"]["sha256"]:
                raise FilmError("This attempt already has a different accepted output; use an explicit new take")
            return job["asset"]
        if request.fingerprint(job["inputs"]) != job["id"]:
            raise FilmError("Original job inputs no longer match its fingerprint")
        needed = {key: job["inputs"][key]["sha256"] for key in request.references if key.startswith("speech:")}
        if needed and synced_audio_hashes != needed:
            raise FilmError("Speaking clip must identify the exact selected performances it was synchronized to")
        finishing = validate_processing(self.root, source, processing, original=job.get("review_file"))
        asset = accept_file(self.root, source, request, job["id"], reported_model=reported_model,
                            reported_revision=reported_revision, source_job_id=(job.get("ticket") or {}).get("id"),
                            synced_audio_hashes=synced_audio_hashes)
        if finishing:
            asset["processing"] = finishing
        self.ledger.finish(job["id"], amount, confirmed=confirmed)
        job.update(state="succeeded", asset=asset)
        job.pop("error", None)
        self.save()
        return asset

    def check_performances(self, assets=None):
        assets = self.accepted() if assets is None else assets
        for event in self.plan.data.get("speech", []):
            asset = assets.get(f"speech:{event['id']}")
            if asset and asset["media"]["duration"] > event["slot"] + 0.05:
                raise FilmError(f"{event['id']}: selected speech exceeds its slot; revise the performance or edit before generation")

    def project(self) -> dict:
        accepted = self.accepted()
        shots = []
        for i, shot in enumerate(self.plan.data["shots"], 1):
            shots.append({"id": shot["id"], "index": i, "title": shot["action"], "durationSec": shot["duration"],
                          "keyframeImage": accepted.get(f"image:{shot['frame']}", {}).get("path"),
                          "videoClipUrl": accepted.get(f"video:{shot.get('source_shot', shot['id'])}", {}).get("path")})
        return {"id": self.plan.data["id"], "title": self.plan.data["title"],
                "nativeTitle": self.plan.data.get("native_title", self.plan.data["title"]),
                "language": self.plan.data.get("language", "zh"), "storyMode": "dramatic_film",
                "filmPlan": self.plan.data, "filmPlanHash": digest(self.plan.data),
                "characters": self.plan.data["characters"], "scenes": shots, "dramaticAssets": accepted,
                "nativeSpend": self.ledger.totals()}

    def checkpoint(self):
        atomic_json(self.root / "project.json", self.project())
