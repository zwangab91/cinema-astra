import copy
from dataclasses import asdict, replace
import json

import pytest

from cinema_astra.assets import file_hash, inside, project_lock
from cinema_astra.attempts import Attempts
from cinema_astra.engine import Engine
from cinema_astra.plan import load, validate
from cinema_astra.routes import FilmError, resolve


@pytest.mark.parametrize("mutation", [
    lambda p: p.update(schema_version=True),
    lambda p: p.update(kind="paperwing"),
    lambda p: p["shots"][0].update(duration=1.01),
    lambda p: p["shots"][0].update(source_seconds=1),
    lambda p: p["images"][0].update(references=[{}]),
    lambda p: p["shots"][0].update(visible_speech=[{}]),
    lambda p: p["shots"][0].update(continuity_in=[]),
    lambda p: p["shots"][0].update(frame=[]),
    lambda p: p.update(budgets={"gemini_usd": float("nan")}),
    lambda p: p["images"][0].update(model="runway:lyria-3-clip"),
    lambda p: p["images"][0].update(references=["missing"]),
])
def test_invalid_plans_fail_before_dispatch(film, mutation):
    mutation(film)
    with pytest.raises(FilmError):
        validate(film)


def line():
    return {"id": "D01", "speaker": "li", "text": "天姥。", "caption": "Tianmu.",
            "at": .25, "slot": 1.5, "delivery": "Quiet Mandarin", "pronunciation": {"天姥": "天母"}}


def test_cycle_and_audio_capability_are_explicit(film):
    film["images"][0]["references"] = ["frame"]
    with pytest.raises(FilmError, match="cycle"):
        validate(film)
    film["images"][0].pop("references")
    film["speech"] = [line()]
    film["shots"][0]["visible_speech"] = ["D01"]
    with pytest.raises(FilmError, match="synchronization"):
        validate(film)


def test_timeline_changes_do_not_remake_speech(film):
    film["speech"] = [line()]
    first = next(r for r in validate(film).requests if r.capability == "speech")
    film["speech"][0].update(at=.4, slot=1.4)
    later = next(r for r in validate(film).requests if r.capability == "speech")
    assert first.fingerprint({}) == later.fingerprint({})
    assert first.prompt == "天母。"
    assert first.settings["original_text"] == "天姥。"


def test_scene_move_reuses_legacy_dialogue_without_new_submission(film, tmp_path, fake, media):
    film["shots"][0].update(model="runway:seedance-2.5", visible_speech=["D01"],
                            duration=3, source_seconds=4, source_in=1)
    film["speech"] = [{**line(), "at": .6}]
    film["prices"] = {"runway:seedance-2.5": {"base": 1, "source": "Test only", "checked_at": "2026-12-13"}}
    engine = Engine(validate(film), tmp_path, fake)
    engine.run(["image:frame", "speech:D01"], max_new_jobs=2)
    request = next(r for r in engine.plan.requests if r.capability == "video")
    legacy = replace(request, settings={**request.settings, "speech": [
        {**request.settings["speech"][0], "offset": 1.5999999999999996}]})
    job = engine.attempts.begin(legacy)
    engine.attempts.waiting(job)
    original_id = job["id"]
    original_request = json.loads(json.dumps(job["request"]))

    # Put the whole scene later in the edit without changing its local performance timing.
    film["shots"].insert(0, {**film["shots"][0], "id": "prefix", "visible_speech": []})
    film["speech"][0]["at"] += 3
    moved = Engine(validate(film), tmp_path, fake)
    current = next(r for r in moved.plan.requests if r.id == "video:T01")
    assert current.fingerprint(moved.attempts.accepted()) == request.fingerprint(moved.attempts.accepted())
    result = moved.run(["video:T01"])
    assert result[0]["attempt_id"] == original_id
    assert fake.calls == ["image:frame", "speech:D01"]
    assert len(moved.attempts.ledger.records) == 3
    sha = moved.attempts.accepted()["speech:D01"]["sha256"]
    moved.import_asset(original_id, media["video"], {"synced_audio_hashes": {"speech:D01": sha}})
    assert moved.run(["video:T01"])[0]["state"] == "cached"
    assert moved.attempts.accepted()["video:T01"]["fingerprint"] == original_id
    assert moved.attempts.jobs[original_id]["request"] == original_request

    film["speech"][0]["at"] += .05
    retimed = Engine(validate(film), tmp_path, fake)
    assert "video:T01" not in retimed.attempts.accepted()


def test_price_change_does_not_remake_image(film):
    first = validate(film).requests[0]
    film["prices"] = {first.route: {"base": .1, "checked_at": "2026-12-13", "source": "Test quote"}}
    assert validate(film).requests[0].fingerprint({}) == first.fingerprint({})


def test_budget_stops_before_post(film, tmp_path, fake):
    film["budgets"]["gemini_usd"] = .01
    engine = Engine(validate(film), tmp_path, fake)
    with pytest.raises(FilmError, match="exceed"):
        engine.run()
    assert fake.calls == []
    assert engine.attempts.jobs == {}
    assert engine.attempts.ledger.records == []


def test_resume_reuses_ticket_and_receipt(film, tmp_path, fake):
    engine = Engine(validate(film), tmp_path, fake)
    engine.run(max_new_jobs=2)
    assert fake.calls == ["image:frame", "video:T01"]
    fake.pending = True
    engine.run()
    fake.pending = False
    engine.run()
    engine.run()
    assert fake.calls == ["image:frame", "video:T01"]
    assert set(engine.attempts.accepted()) == {"image:frame", "video:T01"}
    assert len(engine.attempts.ledger.records) == 2
    video_job = next(j for j in engine.attempts.jobs.values() if j["request"]["id"] == "video:T01")
    assert video_job["inputs"]["image:frame"]["sha256"]


def test_ambiguous_submission_never_resubmits(film, tmp_path, fake):
    fake.fail = True
    engine = Engine(validate(film), tmp_path, fake)
    with pytest.raises(TimeoutError):
        engine.run()
    with pytest.raises(FilmError, match="unknown"):
        engine.run()
    film["images"][0]["take"] = 2
    with pytest.raises(FilmError, match="reconcile"):
        Engine(validate(film), tmp_path, fake).run()
    assert fake.calls == ["image:frame"]
    assert len(engine.attempts.ledger.records) == 1


def test_download_receipt_recovers_interrupted_acceptance(film, tmp_path, fake):
    fake.crash_after_receipt = True
    engine = Engine(validate(film), tmp_path, fake)
    with pytest.raises(RuntimeError):
        engine.run()
    film["production_approved"] = False
    resumed = Engine(validate(film), tmp_path, fake)
    resumed.run(["image:frame"])
    assert "image:frame" in resumed.attempts.accepted()
    assert fake.calls == ["image:frame"]


def test_late_result_retained_after_plan_changes(film, tmp_path, fake, media):
    engine = Engine(validate(film), tmp_path, fake)
    engine.run(max_new_jobs=2)
    job = next(j for j in engine.attempts.jobs.values() if j["request"]["id"] == "video:T01")
    film["shots"][0]["action"] = "He leaves."
    changed = Engine(validate(film), tmp_path, fake)
    changed.resume(job["id"])
    assert changed.attempts.jobs[job["id"]]["state"] == "succeeded"
    assert "video:T01" not in changed.attempts.accepted()


def test_handoff_requires_selected_audio_hashes(film, tmp_path, fake, media):
    film["shots"][0].update(model="runway:seedance-2.5", visible_speech=["D01"], duration=4)
    film["speech"] = [line()]
    film["prices"] = {"runway:seedance-2.5": {"base": 1, "source": "Test only", "checked_at": "2026-12-13"}}
    engine = Engine(validate(film), tmp_path, fake)
    results = engine.run(max_new_jobs=3)
    handoff = next(r for r in results if r["state"] == "waiting_for_asset")
    request = json.loads((tmp_path/"handoffs"/f"{handoff['attempt_id']}.json").read_text())["request"]
    assert request["settings"]["image_mode"] == "reference"
    with pytest.raises(FilmError, match="exact selected"):
        engine.import_asset(handoff["attempt_id"], media["video"])
    sha = engine.attempts.accepted()["speech:D01"]["sha256"]
    asset = engine.import_asset(handoff["attempt_id"], media["video"], {"synced_audio_hashes": {"speech:D01": sha}})
    assert asset["synced_audio_hashes"] == {"speech:D01": sha}
    assert asset["reported_model"] is None


def test_long_performance_stops_dependent_generation(film, tmp_path, fake):
    film["speech"] = [line()]
    film["speech"][0]["slot"] = .5
    engine = Engine(validate(film), tmp_path, fake)
    engine.run(["speech:D01"])
    with pytest.raises(FilmError, match="exceeds its slot"):
        engine.run(["image:frame"])
    assert fake.calls == ["speech:D01"]


def test_external_ticket_waits_for_import_without_api_poll(film, tmp_path, fake, media):
    film["image_model"] = "chatgpt:built-in-image"
    engine = Engine(validate(film), tmp_path, fake)
    job_id = engine.run(["image:frame"])[0]["attempt_id"]
    engine.reconcile(job_id, ticket={"provider": "chatgpt", "id": "known-external-job"})

    def unexpected_poll(*args):
        raise AssertionError("An external handoff must not use the API collector")

    fake.collect = unexpected_poll
    assert engine.resume(job_id)["state"] == "running"
    asset = engine.import_asset(job_id, media["image"], {"source_job_id": "known-external-job"})
    assert asset["source_job_id"] == "known-external-job"
    assert engine.resume(job_id)["state"] == "succeeded"


def test_reference_hash_change_invalidates_dependents(film, tmp_path, fake):
    engine = Engine(validate(film), tmp_path, fake)
    engine.run(max_new_jobs=2)
    engine.run()
    film["images"][0]["take"] = 2
    assert Engine(validate(film), tmp_path, fake).attempts.accepted() == {}


def test_corrupt_media_is_not_regenerated(film, tmp_path, fake):
    engine = Engine(validate(film), tmp_path, fake)
    engine.run()
    asset = engine.attempts.accepted()["image:frame"]
    (tmp_path / asset["path"]).write_bytes(b"broken")
    with pytest.raises(FilmError, match="missing/changed"):
        engine.run()
    assert len(fake.calls) == 1


def test_imported_reference_is_pinned_and_unbilled(film, tmp_path, media):
    film["source_assets"] = [{"id": "concept", "path": str(media["image"]),
                              "sha256": file_hash(media["image"]), "provenance": "Synthetic test reference"}]
    film["images"][0]["references"] = ["concept"]
    attempts = Attempts(tmp_path, validate(film))
    assert "image:concept" in attempts.accepted()
    assert not attempts.ledger.records
    film["source_assets"][0]["sha256"] = "0" * 64
    with pytest.raises(FilmError, match="pinned"):
        Attempts(tmp_path, validate(film)).accepted()


def test_bad_receipts_and_journals_fail_closed(film, tmp_path, fake, media):
    film["image_model"] = "chatgpt:built-in-image"
    engine = Engine(validate(film), tmp_path, fake)
    job_id = engine.run()[0]["attempt_id"]
    with pytest.raises(FilmError, match="actual charged"):
        engine.import_asset(job_id, media["image"], {"confirmed": True})
    assert engine.attempts.jobs[job_id]["state"] != "succeeded"
    (tmp_path / "spend.json").write_text("broken")
    with pytest.raises(FilmError, match="Corrupt spend"):
        Engine(validate(film), tmp_path, fake)


def test_project_paths_and_lock_are_enforced(tmp_path):
    with pytest.raises(FilmError, match="outside"):
        inside(tmp_path, "../escape")
    with project_lock(tmp_path):
        with pytest.raises(FilmError, match="lock"):
            with project_lock(tmp_path):
                pass


def test_unattended_reuses_imported_chatgpt_images(film, tmp_path, fake, media):
    film["image_model"] = "chatgpt:built-in-image"
    film["execution_mode"] = "unattended"
    with pytest.raises(FilmError, match="handoff routes"):
        Engine(validate(film), tmp_path, fake).run()
    assert fake.calls == []
    film["execution_mode"] = "agent-assisted"
    engine = Engine(validate(film), tmp_path, fake)
    job_id = engine.run()[0]["attempt_id"]
    engine.import_asset(job_id, media["image"])
    film["execution_mode"] = "unattended"
    Engine(validate(film), tmp_path, fake).run()
    assert fake.calls == ["video:T01"]
