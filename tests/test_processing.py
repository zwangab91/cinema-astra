import copy

import pytest

from cinema_astra.assets import file_hash, validate_processing
from cinema_astra.engine import Engine
from cinema_astra.plan import validate
from cinema_astra.routes import FilmError


def test_finishing_chain_keeps_base_job_and_binds_every_file(film, tmp_path, fake, media):
    film["image_model"] = "chatgpt:built-in-image"
    engine = Engine(validate(film), tmp_path, fake)
    job_id = engine.run(["image:frame"])[0]["attempt_id"]
    engine.reconcile(job_id, ticket={"provider": "chatgpt", "id": "base-generation-job"})
    original = tmp_path/"original.png"
    original.write_bytes(media["image"].read_bytes())
    # A reversible local finishing operation provides distinct, valid bytes.
    from PIL import Image
    final = tmp_path/"finished.png"
    with Image.open(original) as im:
        im.resize((640, 360)).save(final)
    engine.attempts.jobs[job_id]["review_file"] = "original.png"
    engine.attempts.save()
    with pytest.raises(FilmError, match="requires its processing chain"):
        engine.import_asset(job_id, final)
    steps = [{"operation": "resize", "tool": "Pillow", "input_path": "original.png",
              "input_sha256": file_hash(original), "output_path": "finished.png",
              "output_sha256": file_hash(final), "references": []}]
    accepted = engine.import_asset(job_id, final, {"processing": steps, "source_job_id": "base-generation-job"})
    assert accepted["source_job_id"] == "base-generation-job"
    assert accepted["processing"] == steps
    assert accepted["effective_settings"]["width"] == 640
    steps[0]["tool"] = "mutated by caller"
    assert accepted["processing"][0]["tool"] == "Pillow"


def test_finishing_refuses_broken_chain_and_changed_audio(tmp_path):
    for name, data in (("base", b"base"), ("sync", b"synced"), ("final", b"mixed"), ("audio", b"selected audio")):
        (tmp_path/name).write_bytes(data)
    h = lambda name: file_hash(tmp_path/name)
    steps = [
        {"operation": "lip_sync", "tool": "fal", "endpoint_id": "verified-endpoint",
         "provider_job_id": "sync-job", "input_path": "base", "input_sha256": h("base"),
         "output_path": "sync", "output_sha256": h("sync"), "references": [{"path": "audio", "sha256": h("audio")}]},
        {"operation": "replace_audio", "tool": "ffmpeg", "input_path": "sync", "input_sha256": h("sync"),
         "output_path": "final", "output_sha256": h("final")},
    ]
    assert validate_processing(tmp_path, tmp_path/"final", steps, original="base") == steps
    broken = copy.deepcopy(steps)
    broken[1].update(input_path="base", input_sha256=h("base"))
    with pytest.raises(FilmError, match="does not continue"):
        validate_processing(tmp_path, tmp_path/"final", broken, original="base")
    with pytest.raises(FilmError, match="does not end"):
        validate_processing(tmp_path, tmp_path/"base", steps, original="base")
    (tmp_path/"audio").write_bytes(b"changed recording")
    with pytest.raises(FilmError, match="changed"):
        validate_processing(tmp_path, tmp_path/"final", steps, original="base")
