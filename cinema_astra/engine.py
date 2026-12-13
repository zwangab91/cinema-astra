"""Coordinate requests, receipts and handoffs without a separate workflow service."""
from __future__ import annotations

from dataclasses import asdict
import json
from pathlib import Path

from .adapters import Adapters
from .assets import atomic_json, file_hash, inside, probe
from .attempts import Attempts
from .fal_video import prepare_video
from .plan import AssetRequest, Plan
from .routes import FilmError, Route


class Engine:
    """Call while holding project_lock. Imports and polls never submit a second generation."""

    def __init__(self, plan: Plan, root: Path, adapters=None):
        self.plan, self.root = plan, Path(root)
        self.attempts = Attempts(self.root, plan)
        self.adapters = adapters or Adapters(self.root)

    def prepare(self):
        pending = self.attempts.prepare()
        atomic_json(self.root / "requests.json", {"film_id": self.plan.data["id"], "pending": pending})
        self.attempts.checkpoint()
        return pending

    def review_assets(self):
        """Use retained moving takes for an explicitly marked rough cut; never accept them."""
        assets = dict(self.attempts.accepted())
        for request in self.plan.requests:
            if request.capability != "video" or request.id in assets:
                continue
            candidates = sorted((j for j in self.attempts.jobs.values()
                                 if j["request"]["id"] == request.id and j.get("review_file")),
                                key=lambda j: j["created_at"], reverse=True)
            if not candidates:
                continue
            job = candidates[0]
            receipt = json.loads((self.root / "receipts" / f"{job['id']}.json").read_text())
            path = inside(self.root, job["review_file"])
            sha = file_hash(path)
            if receipt.get("fingerprint") != job["id"] or receipt.get("path") != job["review_file"] or receipt.get("sha256") != sha:
                raise FilmError("Retained review media does not match its receipt")
            current = (self.attempts.find_attempt(request, assets)
                       if all(k in assets for k in request.references) else None)
            assets[request.id] = {"id": request.id, "path": job["review_file"], "sha256": sha,
                                  "media": probe(path, "video"), "review_only": True,
                                  "attempt_id": job["id"], "matches_current_request": bool(current and current["id"] == job["id"])}
        return assets

    def _receipt(self, job, receipt):
        if receipt.get("fingerprint") != job["id"]:
            raise FilmError("Receipt belongs to a different request")
        path = inside(self.root, receipt["path"])
        if file_hash(path) != receipt.get("sha256"):
            raise FilmError("Receipt media hash does not match the file")
        if job["state"] == "succeeded":
            return job["asset"]
        if job["request"]["settings"].get("speech") and not receipt.get("synced_audio_hashes"):
            # API output is retained for inspection; never infer successful lip sync from submission.
            job["review_file"] = receipt["path"]
            self.attempts.waiting(job)
            self.attempts.ledger.finish(job["id"], receipt.get("amount"),
                                        confirmed=receipt.get("confirmed", False), state="generated_review_pending")
            return None
        return self.attempts.complete(job, path, reported_model=receipt.get("reported_model"),
                                     reported_revision=receipt.get("reported_revision"),
                                     amount=receipt.get("amount"), confirmed=receipt.get("confirmed", False),
                                     synced_audio_hashes=receipt.get("synced_audio_hashes"), processing=receipt.get("processing"))

    def resume(self, job_id):
        job = self.attempts.jobs.get(job_id)
        if not job:
            raise FilmError("Unknown attempt ID")
        receipt_path = self.root / "receipts" / f"{job_id}.json"
        if receipt_path.exists():
            receipt = json.loads(receipt_path.read_text())
            self._receipt(job, receipt)
        elif job["state"] == "running":
            request = AssetRequest(**job["request"])
            route = Route(**job["route_spec"])
            # Connector/local jobs are collected by their owning tool or worker, then imported.
            # A known external ticket must not fall through to an unrelated API transport.
            if job.get("execution", route.execution) == "api":
                receipt = self.adapters.collect(request, route, job)
                if receipt:
                    self._receipt(job, receipt)
        elif job["state"] in ("submitting", "outcome_unknown"):
            raise FilmError("Submission outcome is unknown; reconcile the original provider job before resuming")
        self.attempts.checkpoint()
        return {"attempt_id": job_id, "request_id": job["request"]["id"], "state": job["state"],
                **({"review_file": job["review_file"]} if job.get("review_file") else {})}

    def run(self, selected=None, *, max_new_jobs=1, handoff=False):
        selected = set(selected or [r.id for r in self.plan.requests])
        unknown = selected - {r.id for r in self.plan.requests}
        if unknown:
            raise FilmError(f"Unknown asset IDs: {sorted(unknown)}")
        if type(max_new_jobs) is not int or max_new_jobs < 0:
            raise FilmError("max_new_jobs must be a nonnegative integer")
        if self.plan.data.get("execution_mode") == "unattended":
            accepted = self.attempts.accepted()
            required = sorted({r.route for r in self.plan.requests if r.id in selected and r.id not in accepted
                               and (handoff or self.plan.routes[r.route].execution != "api")})
            if required:
                raise FilmError(f"Unattended execution requires imported assets for handoff routes: {required}")
        result, started = [], 0
        for request in self.plan.requests:
            if request.id not in selected:
                continue
            assets = self.attempts.accepted()
            if request.id in assets:
                result.append({"request_id": request.id, "state": "cached"})
                continue
            missing = [r for r in request.references if r not in assets]
            if missing:
                result.append({"request_id": request.id, "state": "blocked", "blocked_by": missing})
                continue
            existing = self.attempts.find_attempt(request, assets)
            if existing:
                result.append(self.resume(existing["id"]))
                continue
            if started >= max_new_jobs:
                result.append({"request_id": request.id, "state": "ready"})
                continue
            route = self.plan.routes[request.route]
            execution = "agent" if handoff else route.execution
            if execution == "api":
                self.adapters.check_access(route)
            job = self.attempts.begin(request, execution=execution)
            started += 1
            try:
                if execution in ("agent", "local"):
                    self.attempts.waiting(job)
                    payload = {"attempt_id": job["id"], "request": job["request"],
                               "route": asdict(route), "execution": execution, "references": job["inputs"],
                               "receipt_fields": ["reported_model", "reported_revision", "amount", "confirmed",
                                                  "source_job_id", "synced_audio_hashes", "processing"],
                               "note": "Import the actual generated file. Do not claim an unreported model identity."}
                    if route.provider == "fal" and request.capability == "video":
                        payload["provider_request"] = prepare_video(self.root, request, route, job)
                    target = self.root / "handoffs" / f"{job['id']}.json"
                    atomic_json(target, payload)
                    result.append({"request_id": request.id, "state": "waiting_for_asset", "handoff": str(target),
                                   "attempt_id": job["id"]})
                else:
                    output = self.adapters.submit(request, route, job)
                    if output.get("ticket"):
                        self.attempts.submitted(job, output["ticket"])
                    elif output.get("receipt"):
                        self._receipt(job, output["receipt"])
                    else:
                        raise FilmError("Submission returned neither a job ticket nor a receipt")
                    result.append({"request_id": request.id, "attempt_id": job["id"], "state": job["state"]})
            except Exception as e:
                # Keep intent and its reservation even after a timeout. No automatic paid retry.
                self.attempts.uncertain(job, type(e).__name__)
                raise
        self.prepare()
        return result

    def import_asset(self, job_id, source, metadata=None):
        job = self.attempts.jobs.get(job_id)
        if not job:
            raise FilmError("Import requires an existing exported attempt ID")
        metadata = dict(metadata or {})
        allowed = {"reported_model", "reported_revision", "amount", "confirmed", "source_job_id", "synced_audio_hashes", "processing"}
        if set(metadata) - allowed:
            raise FilmError(f"Unknown receipt fields: {sorted(set(metadata)-allowed)}")
        if "confirmed" in metadata and type(metadata["confirmed"]) is not bool:
            raise FilmError("confirmed must be boolean")
        for key in ("reported_model", "reported_revision", "source_job_id"):
            if metadata.get(key) is not None and (not isinstance(metadata[key], str) or not metadata[key].strip()):
                raise FilmError(f"{key} must be nonempty text or null")
        source_job_id = metadata.pop("source_job_id", None)
        if source_job_id:
            if job.get("ticket") and job["ticket"]["id"] != source_job_id:
                raise FilmError("Receipt job ID differs from the recorded provider job")
            job["ticket"] = job.get("ticket") or {"provider": job["request"]["route"].split(":")[0], "id": source_job_id}
            self.attempts.save()
        asset = self.attempts.complete(job, Path(source), **metadata)
        self.prepare()
        return asset

    def reconcile(self, job_id, *, ticket=None, failed=False, amount=None):
        job = self.attempts.jobs.get(job_id)
        if not job or job["state"] == "succeeded":
            raise FilmError("Reconciliation requires an unresolved attempt")
        if bool(ticket) == bool(failed):
            raise FilmError("Supply either a known provider ticket or a confirmed failure")
        if ticket:
            if ticket.get("provider") != job["request"]["route"].split(":")[0]:
                raise FilmError("Ticket provider differs from the requested route")
            self.attempts.submitted(job, ticket)
        else:
            job["state"] = "failed"
            self.attempts.save()
        if amount is not None:
            self.attempts.ledger.finish(job_id, amount, confirmed=True, state=job["state"])
        self.attempts.checkpoint()
        return {"attempt_id": job_id, "state": job["state"]}
