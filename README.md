# cinema-astra

AI Film Studio with Astra. A scene-based pipeline for Chinese fantasy cinema, starting with Li Bai's
《梦游天姥吟留别》: photorealistic CGI, cinematic performances and lighting, and traditional Chinese orchestral scoring.

The film is planned through scenes, actions, dialogue, coverage, and an edit. Selected poem passages enter at
dramatic turns. Speech does not determine every shot's duration.

## Film development

- [Tianmu screenplay and pilot package](films/tianmu/README.md): 14-scene Mandarin screenplay targeting 12:30,
  English captions, source notes, a 130-cut full-film manifest and a 90-second farewell-to-dream pilot with 16 shots.
- [Creative brief](docs/TIANMU_CREATIVE_BRIEF.md): dramatic and visual direction.
- [Pipeline design](docs/PIPELINE_DESIGN.md): four model routes, asset provenance, resume behavior, and native-unit budgets.

## Run the pipeline

Python 3.11+, FFmpeg/ffprobe, and a Chinese font such as Noto Sans CJK are required for rendering.

```sh
python -m venv .venv
.venv/bin/pip install -e '.[test]'
.venv/bin/cinema-astra plan films/tianmu/pilot.json
.venv/bin/python -m pytest -q
```

The standalone CLI validates plans, estimates native billing units, exports connector handoffs, dispatches
Gemini/fal requests, resumes known jobs, imports media, and renders accepted shots with four editable audio stems.
The current pilot uses fal Seedance 2.5; `--handoff` also lets its API routes use an authenticated chat connector.
See [the runtime guide](docs/RUNTIME.md) for credentials, imports, resume and rendering.

The executable [pilot](films/tianmu/pilot.json) is 90 seconds, with 16 shots, 21 image requests, seven speech
performances and two music cues. Its production switch is off and four speaking clips remain unpriced.
The full film is still in production; the repository does not contain a finished film. Generated media and
private inputs are ignored by Git. Live provider access and performance quality require production validation.
All sixteen pilot shots now have moving footage, assembled into a visibly labeled 90-second rough cut with
dialogue, score, ambience and Foley. Thirteen shots are selected; three speaking shots still require finishing.
The next fal requests were rejected because the connected account exhausted its credits.
See the [production status](films/tianmu/PRODUCTION_STATUS.md) for the remaining work and billing evidence.
The [full-film plan](films/tianmu/FULL_FILM_PLAN.md) preserves all accepted pilot assets and specifies the remaining
coverage, sound and finishing. Its public manifest also has generation disabled.

## Reference implementations

[StoryVid](https://github.com/zwangab91/storyvid) supplies examples of Gemini/fal requests and cost accounting.
[Cinema](https://github.com/zwangab91/cinema/tree/claude/hopeful-brahmagupta-b7oely) supplies examples of local FLUX,
Qwen3-TTS, audio processing, and editing. **cinema-astra is the development and publication repository for this project.**
