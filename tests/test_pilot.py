import csv
from pathlib import Path

from cinema_astra.plan import load


def test_pilot_matches_editorial_shotlist_and_dialogue():
    folder = Path(__file__).resolve().parents[1] / "films/tianmu"
    plan = load(folder / "pilot.json")
    rows = list(csv.DictReader((folder / "pilot_shots.csv").open()))
    assert plan.duration == 90
    assert len(plan.data["images"]) == 21
    assert len(plan.data["shots"]) == 16
    assert sum(r.settings["seconds"] for r in plan.requests if r.capability == "video") == 122
    assert [(s["id"], s["duration"]) for s in plan.data["shots"]] == [(r["shot_id"], int(r["used_s"])) for r in rows]
    assert {s["id"] for s in plan.data["speech"]} == {"D15", "D16", "D17", "D18", "D19", "D20", "P01"}
    dialogue = (folder/"DIALOGUE_EN.md").read_text()
    assert all(s["text"] in dialogue and s["caption"] in dialogue for s in plan.data["speech"])
    assert len(plan.estimate()["unpriced"]) == 4
    assert not plan.data["production_approved"]
