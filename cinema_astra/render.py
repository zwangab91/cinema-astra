"""FFmpeg edit of accepted shots with independent audio tracks and caption files.

Final export refuses missing/short clips and overlong performances. Animatics are explicitly named and may use
accepted stills; they are never substituted for the final film. All native generated audio is removed in favor of
the selected, editable performances and sound tracks.
"""
from __future__ import annotations

import json
from pathlib import Path
import subprocess

from .assets import atomic_json, inside, probe
from .plan import Plan
from .routes import FilmError


def call(args, cwd=None):
    result = subprocess.run(args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if result.returncode:
        raise FilmError(f"{args[0]} failed: {result.stderr[-1800:]}")


def clock(seconds):
    ms = round(seconds * 1000)
    h, rest = divmod(ms, 3600000)
    m, rest = divmod(rest, 60000)
    s, ms = divmod(rest, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def captions(plan: Plan, assets: dict, root: Path):
    """Keep original written text even when pronunciation substitutions were sent to speech generation."""
    for language in ("zh", "en"):
        entries = []
        for event in plan.data.get("speech", []):
            asset = assets.get(f"speech:{event['id']}")
            duration = asset["media"]["duration"] if asset else event["slot"]
            if duration > event["slot"] + 0.05:
                raise FilmError(f"{event['id']}: performance is {duration:.2f}s, slot {event['slot']:.2f}s; revise the cut")
            line = event["text"] if language == "zh" else event["caption"]
            entries.append((event["at"], event["at"] + duration, line.replace(" / ", "\n")))
        rows = []
        for i, (start, end, text) in enumerate(sorted(entries), 1):
            rows.append(f"{i}\n{clock(start)} --> {clock(end)}\n{text}\n")
        (root / f"subtitles.{language}.srt").write_text("\n".join(rows), encoding="utf-8")


def audio_events(plan: Plan, assets: dict, root: Path, *, draft=False) -> dict[str, list[dict]]:
    result = {"dialogue": [], "music": [], "ambience": [], "effects": []}
    for kind, track in (("speech", "dialogue"), ("music", "music"), ("sound", "effects")):
        for event in plan.data.get(kind, []):
            if kind == "sound":
                path = Path(event["path"])
                if not path.is_absolute():
                    if plan.source is None:
                        raise FilmError("Relative sound paths require a plan file")
                    path = (plan.source.parent / path).resolve()
                if not path.exists() and draft:
                    continue
                meta = probe(path, "speech")
            else:
                asset = assets.get(f"{kind}:{event['id']}")
                if not asset:
                    if draft:
                        continue
                    raise FilmError(f"Missing {kind} asset {event['id']}")
                path, meta = inside(root, asset["path"]), asset["media"]
            source_in = event.get("source_in", 0)
            duration = meta["duration"] if kind == "speech" else event["duration"]
            if kind == "speech" and duration > event["slot"] + 0.05:
                raise FilmError(f"{event['id']}: recorded speech exceeds its editorial slot")
            if source_in + duration > meta["duration"] + 0.03:
                raise FilmError(f"{event['id']}: sound is shorter than the requested edit")
            destination = event.get("track", "effects") if kind == "sound" else track
            result[destination].append({**event, "asset_id": f"{kind}:{event['id']}", "path": str(path),
                                        "duration": duration, "source_in": source_in})
    return result


def stem(events: list[dict], duration: float, target: Path):
    args = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
    filters, labels = [], ["[0:a]"]
    for i, event in enumerate(events, 1):
        args += ["-i", event["path"]]
        chain = (f"[{i}:a]atrim=start={event['source_in']}:duration={event['duration']},asetpts=PTS-STARTPTS,"
                 f"aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,volume={event.get('gain_db', 0)}dB")
        if event.get("fade_in"):
            chain += f",afade=t=in:st=0:d={event['fade_in']}"
        if event.get("fade_out"):
            chain += f",afade=t=out:st={event['duration']-event['fade_out']}:d={event['fade_out']}"
        chain += f",adelay={round(event['at']*1000)}:all=1[a{i}]"
        filters.append(chain)
        labels.append(f"[a{i}]")
    filters.append("".join(labels) + f"amix=inputs={len(labels)}:duration=first:normalize=0,atrim=duration={duration}[mix]")
    args += ["-filter_complex", ";".join(filters), "-map", "[mix]", "-t", str(duration),
             "-c:a", "pcm_s24le", str(target)]
    call(args)


def render(plan: Plan, assets: dict, root: Path, *, draft=False, rough_cut=False, log=print) -> Path:
    if draft and rough_cut:
        raise FilmError("Choose either an animatic or a moving rough cut")
    root = Path(root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    delivery = plan.data.get("delivery", {"width": 1920, "height": 1080, "fps": 24})
    w, h, fps = (delivery[k] for k in ("width", "height", "fps"))
    work = root / (".rough-cut" if rough_cut else ".render")
    work.mkdir(exist_ok=True)
    # Validate every dependency before starting an expensive encode.
    selections = []
    selected_assets = {}
    for shot in plan.data["shots"]:
        asset = assets.get(f"image:{shot['frame']}" if draft else f"video:{shot.get('source_shot', shot['id'])}")
        if not asset:
            raise FilmError(f"Missing {'keyframe' if draft else 'clip'} for {shot['id']}")
        if asset.get("review_only") and not rough_cut:
            raise FilmError(f"Review-only clip for {shot['id']} requires a rough cut")
        if not draft and asset["media"]["duration"] + 1/60 < shot.get("source_in", 0) + shot["duration"]:
            raise FilmError(f"Short clip for {shot['id']}; holding its last frame is not allowed")
        selections.append((shot, inside(root, asset["path"])))
        selected_assets[shot["id"]] = asset
    events = audio_events(plan, assets, root, draft=draft or rough_cut)
    included_audio = {row["asset_id"] for rows in events.values() for row in rows}
    missing_audio = [f"{kind}:{row['id']}" for kind in ("speech", "music", "sound")
                     for row in plan.data.get(kind, []) if f"{kind}:{row['id']}" not in included_audio]
    captions(plan, assets, root)
    segments = []
    cursor = 0
    for shot, source in selections:
        target = work / f"{shot['id']}.mp4"
        args = ["ffmpeg", "-v", "error", "-y"]
        if draft:
            args += ["-loop", "1", "-framerate", str(fps)]
        else:
            args += ["-ss", str(shot.get("source_in", 0))]
        picture_filter = f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps}"
        if draft or rough_cut:
            label = "STORYBOARD PREVIEW" if draft else "MOTION ROUGH CUT"
            picture_filter += (f",drawtext=text='{label}':fontcolor=white@0.8:"
                               f"fontsize={max(10, round(h/45))}:x=w*0.025:y=h*0.025:"
                               "box=1:boxcolor=black@0.45:boxborderw=6")
        title_rows = []
        for title in plan.data.get("titles", []):
            start, end = max(0, title["at"]-cursor), min(shot["duration"], title["at"]+title["duration"]-cursor)
            if end > start:
                title_rows.append(f"{len(title_rows)+1}\n{clock(start)} --> {clock(end)}\n{title['text']}\n{title['caption']}\n")
        if title_rows:
            title_file = work / f"titles-{shot['id']}.srt"
            title_file.write_text("\n".join(title_rows), encoding="utf-8")
            picture_filter += f",subtitles=filename={title_file.name}:force_style='FontName=Noto Sans CJK SC,Fontsize=24,Alignment=5,Outline=1,Shadow=0'"
        args += ["-i", str(source), "-an", "-t", str(shot["duration"]),
                 "-vf", picture_filter,
                 "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-threads", "2", str(target)]
        call(args, cwd=work)
        cursor += shot["duration"]
        segments.append(target)
        log(f"[film] cut {shot['id']} ({shot['duration']:g}s)")
    concat = work / "concat.txt"
    concat.write_text("\n".join("file '" + p.name + "'" for p in segments) + "\n", encoding="utf-8")
    picture = work / "picture.mp4"
    call(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "1", "-i", str(concat),
          "-c", "copy", str(picture)])
    stems = root / "stems"
    stems.mkdir(exist_ok=True)
    for track, rows in events.items():
        stem(rows, plan.duration, stems / f"{track}.wav")
    mixed = work / "mix.wav"
    call(["ffmpeg", "-v", "error", "-y", "-i", str(stems/"dialogue.wav"), "-i", str(stems/"music.wav"),
          "-i", str(stems/"ambience.wav"), "-i", str(stems/"effects.wav"), "-filter_complex",
          "[0:a][1:a][2:a][3:a]amix=inputs=4:normalize=0,alimiter=limit=0.95:level=false:latency=true[mix]",
          "-map", "[mix]", "-ar", "48000", "-c:a", "pcm_s24le", str(mixed)])
    target = root / ("animatic.mp4" if draft else "rough-cut.mp4" if rough_cut else "master.mp4")
    call(["ffmpeg", "-v", "error", "-y", "-i", str(picture), "-i", str(mixed),
          "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k",
          "-t", str(plan.duration), "-movflags", "+faststart", str(target)])
    measured = probe(target, "video")
    if abs(measured["duration"] - plan.duration) > 1 / fps + 0.005:
        raise FilmError("Rendered duration differs from the editorial timeline")
    atomic_json(root / ("animatic-report.json" if draft else "rough-cut-report.json" if rough_cut else "render-report.json"),
                {"kind": "animatic" if draft else "motion_rough_cut" if rough_cut else "film", "file": target.name, "media": measured,
                 "target_seconds": plan.duration, "shots": len(selections),
                 "source_media": {shot["id"]: selected_assets[shot["id"]]["media"]
                                  for shot, _ in selections},
                 "reused_shots": {shot["id"]: {"source_shot": shot["source_shot"],
                                              "sha256": selected_assets[shot["id"]]["sha256"],
                                              "source_in": shot.get("source_in", 0), "duration": shot["duration"]}
                                  for shot, _ in selections if "source_shot" in shot},
                 "draft_missing_audio": (draft or rough_cut) and bool(missing_audio), "missing_audio": missing_audio,
                 "review_only_clips": {shot["id"]: {key: selected_assets[shot["id"]][key]
                                                   for key in ("attempt_id", "sha256", "matches_current_request")}
                                       for shot, _ in selections if not draft and selected_assets[shot["id"]].get("review_only")},
                 "sound_review": "pending human listening", "performance_review": "pending human review",
                 "captions": ["subtitles.zh.srt", "subtitles.en.srt"], "mix_peak_limiter": 0.95})
    return target
