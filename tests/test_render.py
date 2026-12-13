import json

import pytest

from cinema_astra.assets import probe
from cinema_astra.adapters import Adapters
from cinema_astra.engine import Engine
from cinema_astra.plan import validate
from cinema_astra.plan import AssetRequest
from cinema_astra.render import render
from cinema_astra.routes import FilmError


def test_final_edit_stems_captions_and_intertitle(film, tmp_path, fake, media):
    film["speech"] = [{"id": "D01", "speaker": "li", "text": "长安的？", "caption": "From Chang'an?",
                       "at": .25, "slot": 1.5, "delivery": "Quiet question"}]
    film["titles"] = [{"id": "I01", "text": "东鲁", "caption": "Eastern Lu", "at": .5, "duration": 1}]
    film["sound"] = [{"id": "room", "path": str(media["speech"]), "at": 0, "duration": 1,
                      "track": "ambience", "license": "Synthetic test silence"}]
    plan = validate(film)
    engine = Engine(plan, tmp_path, fake)
    engine.run(max_new_jobs=3)
    engine.run()
    output = render(plan, engine.attempts.accepted(), tmp_path, log=lambda _: None)
    meta = probe(output, "video")
    assert meta["duration"] == pytest.approx(2, abs=1/24)
    assert meta["has_audio"] and meta["width"] == 320 and meta["fps"] == 24
    assert {p.name for p in (tmp_path/"stems").iterdir()} == {"dialogue.wav", "music.wav", "ambience.wav", "effects.wav"}
    assert "00:00:00,250 --> 00:00:01,250" in (tmp_path/"subtitles.en.srt").read_text()
    assert "东鲁" in (tmp_path/".render/titles-T01.srt").read_text()
    assert "东鲁" not in (tmp_path/"subtitles.zh.srt").read_text()
    assert json.loads((tmp_path/"render-report.json").read_text())["kind"] == "film"


def test_stills_are_only_an_explicit_animatic(film, tmp_path, fake):
    film["sound"] = [{"id": "missing_room", "path": str(tmp_path/"missing.wav"), "at": 0,
                      "duration": 1, "track": "ambience", "license": "Unfinished production sound"}]
    plan = validate(film)
    engine = Engine(plan, tmp_path, fake)
    engine.run(["image:frame"])
    assets = engine.attempts.accepted()
    with pytest.raises(FilmError, match="Missing clip"):
        render(plan, assets, tmp_path)
    assert render(plan, assets, tmp_path, draft=True, log=lambda _: None).name == "animatic.mp4"
    assert not (tmp_path/"master.mp4").exists()
    report = json.loads((tmp_path/"animatic-report.json").read_text())
    assert report["draft_missing_audio"]
    assert report["missing_audio"] == ["sound:missing_room"]


def test_short_video_and_audio_are_refused(film, tmp_path, fake):
    plan = validate(film)
    engine = Engine(plan, tmp_path, fake)
    engine.run(max_new_jobs=2)
    engine.run()
    assets = engine.attempts.accepted()
    assets["video:T01"]["media"]["duration"] = 1
    with pytest.raises(FilmError, match="Short clip"):
        render(plan, assets, tmp_path)


def test_flashback_cuts_original_footage_without_a_new_request(film, tmp_path, fake):
    film["shots"].append({**film["shots"][0], "id": "flashback", "source_shot": "T01",
                          "duration": 1, "source_in": 2})
    plan = validate(film)
    assert [r.id for r in plan.requests if r.capability == "video"] == ["video:T01"]
    engine = Engine(plan, tmp_path, fake)
    engine.run(max_new_jobs=2)
    engine.run()
    output = render(plan, engine.attempts.accepted(), tmp_path, log=lambda _: None)
    assert probe(output, "video")["duration"] == pytest.approx(3, abs=1/24)
    assert fake.calls == ["image:frame", "video:T01"]
    report = json.loads((tmp_path/"render-report.json").read_text())
    assert report["reused_shots"]["flashback"] == {
        "source_shot": "T01", "source_in": 2, "duration": 1,
        "sha256": engine.attempts.accepted()["video:T01"]["sha256"]}
    film["shots"][1]["source_in"] = 4
    with pytest.raises(FilmError, match="source is shorter"):
        validate(film)
    film["shots"][1].update(source_in=2, source_shot="flashback")
    with pytest.raises(FilmError, match="earlier generated shot"):
        validate(film)


def test_moving_rough_cut_preserves_unaccepted_older_take(film, tmp_path, fake, media):
    engine = Engine(validate(film), tmp_path, fake)
    engine.run(max_new_jobs=2)
    job = next(j for j in engine.attempts.jobs.values() if j["request"]["id"] == "video:T01")
    receipt = Adapters(tmp_path).save_output(AssetRequest(**job["request"]), job,
                                           media["video"].read_bytes(), "video/mp4")
    job["review_file"] = receipt["path"]
    engine.attempts.waiting(job)
    film["shots"][0]["take"] = 2
    engine = Engine(validate(film), tmp_path, fake)
    assets = engine.review_assets()
    assert assets["video:T01"]["review_only"]
    assert not assets["video:T01"]["matches_current_request"]
    with pytest.raises(FilmError, match="Review-only clip"):
        render(engine.plan, assets, tmp_path)
    result = render(engine.plan, assets, tmp_path, rough_cut=True, log=lambda _: None)
    assert result.name == "rough-cut.mp4" and not (tmp_path/"master.mp4").exists()
    report = json.loads((tmp_path/"rough-cut-report.json").read_text())
    assert report["kind"] == "motion_rough_cut" and "T01" in report["review_only_clips"]
    assert "video:T01" not in engine.attempts.accepted()
    assert engine.attempts.jobs[job["id"]]["state"] == "waiting_for_asset"
    (tmp_path/receipt["path"]).write_bytes(b"changed")
    with pytest.raises(FilmError, match="does not match"):
        engine.review_assets()
