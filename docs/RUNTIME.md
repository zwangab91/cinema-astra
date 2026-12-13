# Running Cinema Astra

The standalone CLI uses one request journal and one spend ledger. It does not import StoryVid. Gemini/fal request
shapes are based on the pinned reference code and tested with offline HTTP fixtures; listing a route does not
claim a successful live account test.

## Install and inspect

Use Python 3.11+, FFmpeg/ffprobe and a Chinese font such as Noto Sans CJK.

```sh
python -m venv .venv
.venv/bin/pip install -e '.[test]'
.venv/bin/cinema-astra routes
.venv/bin/cinema-astra plan films/tianmu/pilot.json
.venv/bin/python -m pytest -q
```

`plan` validates references, scene IDs, timing, capabilities and price overrides without network access or media
files. The pilot selects fal video and has four unpriced reference-mode speaking clips. Historical model estimates are not current quotes or
an all-in production budget; sound acquisition, review, storage and upscaling are outside these subtotals.

The complete Tianmu edit is in `films/tianmu/film.json`. A silent flashback may set `source_shot` to an earlier
generated shot. It must retain that source's frame and source length, use an in-point within the actual media,
and omit generation overrides and visible dialogue. It creates no new video request; rendering records the
reused source hash and trim. Reuse chains and forward references are refused.

Moving a scene and its dialogue together preserves local synchronization. Calculated offsets are rounded to
nanosecond precision. The journal also recognizes older floating-point representations without changing their
original job IDs, receipt fingerprints or spend entries; a real timing, prompt, take or reference change remains
a different request.

## Prepare and budget

Place the approved concept image at `inputs/visual_concept.png`. Its SHA256 is pinned in the plan; other users must
supply their own reference and update its path, hash and provenance. It is not redistributed. Sound paths identify
required recordings, which must exist for final rendering. Relative paths resolve against the plan file.

```sh
.venv/bin/cinema-astra prepare films/tianmu/pilot.json --project work/tianmu-pilot
```

This creates `requests.json` and `project.json`, copies pinned references into content-addressed storage and
reports missing dependencies. Private inputs, generated media and project state are ignored by Git.

For an authorized generation pass, use a private plan with `production_approved: true` and `budgets` for every
used native unit: `gemini_usd`, `fal_usd`, `runway_credits`, `chatgpt_image_requests`, `local_compute_seconds`.
`budget_usd` optionally caps combined Gemini/fal reservations. Request counts are not dollar charges. Missing
prices or budgets refuse submission. A provider's actual bill can exceed its estimate; the next job is checked
against updated totals. Keep contingency in the production budget.

`prices` accepts a route-specific object with `base`, `per_second`, `per_reference`, `source` and `checked_at`.
At least `base` or `per_second`, a real source, and a `YYYY-MM-DD` date are required. The unit comes from the route.
Quotes must apply to the selected model, resolution, audio settings and duration.

## Generate and hand off

API routes use `GEMINI_API_KEY` or `FAL_KEY` from the execution environment. Never put credentials in a plan or
commit them. ChatGPT images and Runway connectors use session-assisted handoffs. Local FLUX/Qwen routes export the
same protocol for a separately provisioned worker; this package does not download weights or install GPU libraries.

The pilot uses `fal:seedance-2.5` for twelve non-speaking shots and `fal:seedance-2.5-reference` for four
visible-dialogue shots. They are explicit endpoint variants of the same model family:

| Route | Exact endpoint | Image and audio behavior |
| --- | --- | --- |
| `fal:seedance-2.5` | `bytedance/seedance-2.5/us/image-to-video` | One starting image; generated audio off |
| `fal:seedance-2.5-reference` | `bytedance/seedance-2.5/reference-to-video` | Image references and a timed selected-speech guide; generated speech on when a guide is supplied |

For an authenticated fal connector in chat, use the same route with an explicit handoff:

```sh
.venv/bin/cinema-astra run /absolute/path/to/private-plan.json --project work/tianmu-pilot \
  --asset video:T01 --handoff
```

This needs no workspace API key, but still enforces approval, a dated quote, the native-unit budget and dependency
hashes. The handoff includes `provider_request.endpoint_id`, native parameters and local `media_inputs` bindings.
Upload those files using the connected provider's supported method, bind actual returned URLs, and submit once.
Persist the connector's submission key before dispatch and its returned job handles before polling. Import the
actual result through the same attempt. The connector may require attachments or hosted URLs for larger inputs;
do not interpret a local path as a public URL. Without `--handoff`, fal runs through the standalone API and needs
`FAL_KEY`. Switching executors does not create a second take or let `resume` poll a connector job with an API key.

```sh
.venv/bin/cinema-astra run films/tianmu/pilot.json --project work/tianmu-pilot --asset image:li_bai
```

`run` starts at most one new request by default; `--max-new-jobs N` explicitly allows a larger pass. It uses exactly
the configured provider. API video jobs return tickets; another run polls existing jobs once instead of submitting
again. Session/local routes write `handoffs/<attempt-id>.json`. Use the exact prompt, ordered references and
supported settings in the selected tool, then import its actual output:

```sh
.venv/bin/cinema-astra import films/tianmu/pilot.json --project work/tianmu-pilot \
  --job ATTEMPT_ID --file /absolute/path/to/output.png --receipt /absolute/path/to/receipt.json
```

Receipt fields are `reported_model`, `reported_revision`, `source_job_id`, `amount`, `confirmed`, and
`synced_audio_hashes`, with optional `processing` for finishing. Leave unreported identities unknown. Use
`confirmed: true` only with the actual charged amount in the route's unit; token-based dollar calculations remain
estimates. Speaking clips must identify the
selected performance hashes, e.g. `{"synced_audio_hashes":{"speech:D15":"SHA256_OF_SELECTED_AUDIO"}}`. This records
provenance; it does not prove convincing lip synchronization. Inspect the performance.

If a retained `review_file` is changed by lip sync, an audio replacement or another finishing operation, the import
must include a `processing` array. Each step requires `operation`, `tool`, `input_path`, `input_sha256`,
`output_path` and `output_sha256`. Optional `endpoint_id` and `provider_job_id` identify a paid finishing job;
`references` contains objects with `path` and `sha256` for its audio or other inputs. All paths resolve inside the
private project. Retain every referenced file: import verifies its hash, continuity between steps, the original
review file and the final imported bytes. These records describe completed work; importing them never runs it.

Keep the base generation's `source_job_id` and cost in the receipt. Record finishing charges separately in the
spend ledger, with durable submission/job records before polling, so finishing does not erase or double-count the
base generation. This is an explicit reviewed operation, not an automatic paid retry. For T01, the chain is
Seedance output → Sync 3 using the timed speech guide → FFmpeg audio replacement using the original recording.

Fal speaking clips use `conditioning/<attempt-id>/speech.mp3`, a timed reference generated from the original
recordings without speeding them up. Short lines receive silence around them to fit the complete source shot;
lines crossing a cut are trimmed at the source boundary. The guide satisfies the endpoint's minimum audio length.
Its source hashes, timing recipe and own hash are retained. The editor still mixes the original recordings.
Direct API speaking results remain `waiting_for_asset` with a `review_file` until an explicit reviewed import
supplies the performance hashes. This gate prevents a successful API response from being mistaken for good lip sync.
In the live T01 trial, two Seedance takes changed phrase timing; explicit timestamps in the second prompt did not correct it.
A separate `fal-ai/sync-lipsync/v3` finishing pass restored the guide's audio timing; the original WAV supplies the
review mix. This single-shot result does not establish reliable lip synchronization for every shot or speaker.

Runway's current selected-audio path uses the shot image as `referenceImages[0]` together with
`referenceAudio`, not `startFrame`. Handoffs mark this as `settings.image_mode: reference`. The image guides
identity and composition; it does not guarantee the clip's exact opening frame. Upload the image once and use
its returned asset URL and ID. An exact start frame cannot currently be combined with those references.

Requested settings and measured output properties are recorded separately. A portrait character reference may
still be useful for a landscape film. Each rendered shot reports its native dimensions, frame rate and duration.

`execution_mode: unattended` reuses accepted session-generated assets, but refuses missing handoff work before
paid dispatch. Local workers currently require an explicit handoff rather than automatic process orchestration.

## Recover without duplicate submissions

```sh
.venv/bin/cinema-astra resume films/tianmu/pilot.json --project work/tianmu-pilot --job ATTEMPT_ID
```

Original job inputs are retained, so a late result is saved even after the plan changes, without selecting it for
the changed request. A saved download receipt can recover interrupted acceptance. Unknown submission outcomes
require reconciliation; never delete the journal to retry.

After checking the provider, use `reconcile --job ID --ticket ticket.json` to attach its known job, or `--failed`
for a confirmed failure. `--charged AMOUNT` records an actual charge, including zero only when confirmed.
Otherwise the reservation remains conservative. Known failures need an explicit new `take`; unresolved jobs
block another submission for that asset. No automatic paid retry or provider fallback occurs.
For agent/local attempts, including API routes exported with `--handoff`, `resume` retains a known external ticket while waiting for the connector or worker's
output; it does not poll a direct API. Collect through that provider and use `import` with the same job ID.

## Render

```sh
.venv/bin/cinema-astra render films/tianmu/pilot.json --project work/tianmu-pilot --animatic
.venv/bin/cinema-astra render films/tianmu/pilot.json --project work/tianmu-pilot --rough-cut
.venv/bin/cinema-astra render films/tianmu/pilot.json --project work/tianmu-pilot
```

The first makes an explicitly named and visibly marked `animatic.mp4` from accepted keyframes, permitting
missing temporary audio. Its report lists every missing speech, music, ambience or effects input.
The second makes `rough-cut.mp4`, visibly marked **MOTION ROUGH CUT**, using accepted clips and retained moving
review takes. Every shot must have a real moving source. The report identifies review-only clips and whether each
matches the current request; an older take may remain visible while its correction is pending. Files are checked
against their retained receipts. This does not accept the takes, submit jobs, or relax final-export requirements.
Missing temporary audio is listed explicitly. `--animatic` and `--rough-cut` cannot be combined.

The third makes `master.mp4` from accepted moving clips and required audio. Short clips and overlong performances
are refused; the renderer never pads shots with frozen faces, loops footage or speeds up speech to make it fit.
Review-only clips cannot be passed off as a final export.

Outputs include Chinese/English dialogue SRTs, bilingual intertitles composed in the picture, four WAV stems
(`dialogue`, `music`, `ambience`, `effects`), and a measured render report. Native clip audio is removed in favor
of selected tracks. Peak limiting is not loudness certification. Listening and performance review remain human
production checks.
