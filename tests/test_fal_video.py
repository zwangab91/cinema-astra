import base64
import json
import subprocess
import wave
from dataclasses import asdict
from unittest.mock import Mock

import pytest

from cinema_astra.adapters import Adapters
from cinema_astra.assets import file_hash, probe
from cinema_astra.engine import Engine
from cinema_astra.fal_video import prepare_video
from cinema_astra.plan import VideoRequest, validate
from cinema_astra.routes import FilmError, resolve
from cinema_astra.transports import Fal


def dialogue_plan(film):
    film["clip_model"] = "fal:seedance-2.5-reference"
    film["shots"][0].update(duration=4, source_seconds=6, source_in=1, visible_speech=["D01"])
    film["speech"] = [{"id": "D01", "speaker": "li", "text": "天姥。", "caption": "Tianmu.",
                       "at": .6, "slot": 1.5, "delivery": "Quiet Mandarin"}]
    film["prices"] = {"fal:seedance-2.5-reference": {
        "base": 1, "source": "Synthetic test quote, not provider pricing", "checked_at": "2026-12-13"}}
    return validate(film)


def test_fal_handoff_reuses_assets_and_never_polls_direct_api(film, tmp_path, fake, media):
    plan = dialogue_plan(film)
    engine = Engine(plan, tmp_path, fake)
    engine.run(["image:frame", "speech:D01"], max_new_jobs=2)
    original = engine.attempts.accepted()
    fake.check_access = Mock(side_effect=AssertionError("Connector must not need an API key"))
    result = engine.run(["video:T01"], handoff=True)[0]
    payload = json.loads(open(result["handoff"]).read())
    assert payload["execution"] == "agent"
    assert payload["route"]["execution"] == "api"
    assert payload["provider_request"]["endpoint_id"] == "bytedance/seedance-2.5/reference-to-video"
    guide = payload["provider_request"]["media_inputs"]["audio_urls"][0]
    assert guide["recipe"]["sources"] == {"speech:D01": original["speech:D01"]["sha256"]}
    assert guide["recipe"]["events"][0]["offset"] == 1.6
    assert probe(tmp_path/guide["path"], "speech")["duration"] == pytest.approx(6, abs=.1)
    job_id = result["attempt_id"]
    assert engine.attempts.ledger.record_for(job_id)["amount"] == 1
    engine.reconcile(job_id, ticket={"provider": "fal", "id": "existing-fal-job"})
    fake.collect = Mock(side_effect=AssertionError("Connector job must not be API-polled"))
    assert engine.resume(job_id)["state"] == "running"
    assert engine.run(["video:T01"])[0]["state"] == "running"
    assert engine.attempts.accepted() == original


def test_handoff_still_checks_budget_and_unattended_mode(film, tmp_path):
    film["clip_model"] = "fal:seedance-2.5"
    film["image_model"] = "chatgpt:built-in-image"
    film["budgets"]["chatgpt_image_requests"] = 0
    engine = Engine(validate(film), tmp_path)
    with pytest.raises(FilmError, match="exceed"):
        engine.run(["image:frame"], handoff=True)
    assert not engine.attempts.jobs
    film["execution_mode"] = "unattended"
    with pytest.raises(FilmError, match="Unattended"):
        Engine(validate(film), tmp_path).run(handoff=True)


def test_dialogue_api_output_waits_for_review(film, tmp_path, fake, media):
    engine = Engine(dialogue_plan(film), tmp_path, fake)
    engine.run(max_new_jobs=3)
    job = next(j for j in engine.attempts.jobs.values() if j["request"]["id"] == "video:T01")
    # The fake clip is shorter than the requested handled source; output must still wait for review.
    result = engine.resume(job["id"])
    assert result["state"] == "waiting_for_asset" and result["review_file"]
    assert engine.attempts.ledger.record_for(job["id"])["state"] == "generated_review_pending"
    assert "video:T01" not in engine.attempts.accepted()
    engine.resume(job["id"])
    assert fake.calls.count("video:T01") == 1


def test_fal_api_sends_images_and_timed_audio_to_exact_endpoint(tmp_path, media):
    audio_path = tmp_path / "voice.wav"
    # An audible one-second source makes the leading-silence check meaningful.
    with wave.open(str(audio_path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(24000)
        import math, struct
        w.writeframes(b"".join(struct.pack("<h", int(4000*math.sin(2*math.pi*440*n/24000))) for n in range(24000)))
    image_path = tmp_path / "image.png"
    image_path.write_bytes(media["image"].read_bytes())
    request = VideoRequest("video:T01", "fal:seedance-2.5-reference", "The friend speaks.",
                           ("image:frame", "speech:D01"), settings={"seconds": 8, "resolution": "720p",
                           "aspect_ratio": "16:9", "speech": [{"id": "D01", "offset": 1.6, "slot": 2}]})
    job = {"id": "test-job", "request": asdict(request), "inputs": {
        "image:frame": {"path": "image.png", "sha256": file_hash(image_path), "media": {"mime_type": "image/png"}},
        "speech:D01": {"path": "voice.wav", "sha256": file_hash(audio_path)}}}
    http = Mock()
    http.post.return_value.status_code = 200
    http.post.return_value.json.return_value = {"request_id": "one", "status_url": "https://queue.fal.run/status",
                                              "response_url": "https://queue.fal.run/result"}
    adapter = Adapters(tmp_path, fal=Fal(key="test", session=http))
    adapter.submit(request, resolve(request.route, "video"), job)
    assert http.post.call_args.args[0] == "https://queue.fal.run/bytedance/seedance-2.5/reference-to-video"
    body = http.post.call_args.kwargs["json"]
    assert body["duration"] == "8" and body["aspect_ratio"] == "16:9"
    assert body["image_urls"][0].startswith("data:image/png;base64,")
    assert body["audio_urls"][0].startswith("data:audio/mpeg;base64,")
    assert "image_url" not in body and body["generate_audio"] is True
    assert "@Audio1" in body["prompt"]
    compressed = base64.b64decode(body["audio_urls"][0].split(",", 1)[1])
    assert len(compressed) < 64*1024
    decoded = subprocess.run(["ffmpeg", "-v", "error", "-i", "pipe:0", "-f", "s16le", "pipe:1"],
                             input=compressed, capture_output=True, check=True).stdout
    import array
    samples = array.array("h", decoded)
    assert max(abs(x) for x in samples[:24000]) < 5
    assert max(abs(x) for x in samples[48000:60000]) > 1000
    assert max(abs(x) for x in samples[96000:120000]) < 5
    prepared = prepare_video(tmp_path, request, resolve(request.route, "video"), job)
    guide = prepared["media_inputs"]["audio_urls"][0]
    (tmp_path/guide["path"]).write_bytes(b"changed")
    with pytest.raises(FilmError, match="conditioning changed"):
        prepare_video(tmp_path, request, resolve(request.route, "video"), job)
