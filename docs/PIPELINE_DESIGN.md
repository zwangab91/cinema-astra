# Cinema Astra: scene-based film pipeline

**Implementation target: this repository, `zwangab91/cinema-astra`.** StoryVid and Cinema are reference
implementations. This project has its own film plan, runtime, and publication history.

Status: the standalone CLI and executable pilot are implemented; live production validation is pending. See the
[runtime guide](RUNTIME.md). The first film is a 10–15-minute
Mandarin fantasy drama inspired by 《梦游天姥吟留别》, developed in the
[creative brief](TIANMU_CREATIVE_BRIEF.md) and [screenplay package](../films/tianmu/README.md).

## Keep the pipeline small

Use one scene plan and four independently selectable capabilities:

| Selection | Purpose | Project preference |
| --- | --- | --- |
| `image_model` | Character/location references and shot keyframes | `chatgpt:built-in-image` for agent-assisted work |
| `clip_model` | Motion and performances from accepted frames | fal Seedance 2.5 for this pilot; explicit reference-mode overrides for visible dialogue |
| `speech_model` | Stable character voices and selected poetic voiceover | Gemini TTS or a provisioned Qwen3-TTS worker |
| `music_model` | Editable orchestral cues | A verified Lyria Clip or Pro route |

A route is `provider:model`. Sharing a family name does not establish the same backend revision, parameters,
quality, endpoint, or credit balance. Record requested and provider-reported identities separately; unknown model
revisions remain unknown. Never silently switch providers after an error.

Four typed requests—`ImageRequest`, `VideoRequest`, `SpeechRequest`, and `MusicRequest`—use one submit/collect
adapter interface. They share validation, assets, attempts,
budgets, and receipts. There is no need for a general-purpose workflow engine or a fifth generator for sound effects:
recorded, licensed, procedural, or generated sound can be imported as editable audio assets.

## Film plan

The plan records scenes, characters, shots, speech events, music, sound, and intertitles. It separates narrative
structure, visual style, and execution mode. A photorealistic style does not itself create a dramatic story.

- **Scene:** location/time, character objective, dramatic turn and blocking.
- **Shot:** stable ID, scene, framing, action/reaction, camera intention, editorial duration, source in-point,
  generation duration, references, continuity in/out, and any visible-speech requirements.
- **Character:** stable identity, costume and a voice binding. One Li Bai voice serves dialogue and verse.
- **Speech event:** original text, English caption, speaker, delivery, pronunciation controls, position and allotted
  slot. One event may cross cuts; a shot may contain no speech.
- **Music/sound:** independently placed cues, source in-points, gain and fades, with provenance and rights for imports.
- **Intertitle:** nonspoken text in both languages, composed in post-production.

First build a timed animatic with temporary performances. Measure final voices and fit the edit before dependent
clips. If a line or action needs more time, revise the performance or cut. Do not fill the film with narration,
time-stretch speech, loop footage, or hold a frozen face to reach a target duration.

The photorealistic profile governs materials, lighting, costume, camera and identity across all generated assets.
Reference order and purpose remain explicit. A route that cannot accept the necessary references must refuse the
request before spending rather than silently dropping them.

## Model catalog

These route names distinguish the integrations discussed for the film. Listing is not proof of account access or
a tested production result. Current transport and price evidence belong in the registry and the dry-run report.

| Capability | Route | Execution / evidence |
| --- | --- | --- |
| Image | `chatgpt:built-in-image` | Agent handoff; exact backend identity unreported |
| Image | `gemini:gemini-nano-banana-2.1` | Native Gemini request pattern demonstrated in StoryVid |
| Image | `gemini:gemini-nano-banana-3` | Registered Gemini option in StoryVid |
| Image | `fal:gpt-image-2.6` | StoryVid's fal GPT Image 2.6 Sunburst endpoint; does not identify ChatGPT's backend |
| Image | `fal:flux-3.1` | Hosted fal model; distinct from local FLUX.2 klein |
| Image | `local:flux-2-klein-4b` | Isolated worker based on Cinema; weights/dependencies must be provisioned and pinned |
| Video | `gemini:gemini-omni-1.2-flash` | Native Interactions request pattern demonstrated in StoryVid |
| Video | `fal:seedance-2.5` | US image-to-video endpoint; exact start image, generated audio off |
| Video | `fal:seedance-2.5-reference` | Live schema verified: image/audio references, timed speech conditioning, direct API or explicit connector handoff; performance review required |
| Video | `runway:seedance-2.5` | Connector supports image and audio references; agent handoff until standalone API access is verified |
| Speech | `gemini:gemini-3.8-flash-tts` | Native Gemini speech request pattern |
| Speech | `runway:gemini-3.8-flash-tts` | Connected Runway speech capability; distinct billing |
| Speech | `local:qwen3-tts-customvoice` | Isolated Qwen3-TTS worker; configured voice and measured sample rate |
| Music | `gemini:lyria-3-clip-preview` | Native streamed music request pattern |
| Music | `gemini:lyria-3-pro-preview` | Catalog evidence; verify direct transport, account access and price |
| Music | `runway:lyria-3-clip` | Connected Runway music capability |
| Music | `runway:lyria-3-pro` | Connected Runway music capability |

Lyria generates music, not spoken dialogue. Google's `lyria-3-clip-preview` and `lyria-3-pro-preview` correspond to
advertised Clip/Pro variants; they are not established as identical deployments to the Runway variants. Do not add
an ambiguous `lyria-3-clip-pro` alias.

## Execution and image handoff

**Agent-assisted:** export pending requests with IDs, prompts, ordered reference hashes, effective settings and
estimates. An agent uses the selected connected tool and returns a receipt with the generated file, available
model metadata and source job ID. This is how ChatGPT's built-in image generator participates; a Python program
cannot directly call that built-in tool as a public API.

An API route can also use `run --handoff` when a connected provider tool is available. This changes the executor,
not the selected provider/model or asset fingerprint. The attempt records its actual executor so a connector job
is collected through that connector, even when the route also has a direct API adapter. A connected fal account
can use its own credits in chat without exposing its API key; standalone execution requires `FAL_KEY`.

**Unattended:** use API adapters and accepted imports. Local workers initially use an explicit handoff, not an
automatically managed process. Refuse missing handoff work before paid dispatch. Reusing accepted ChatGPT images
does not require a new ChatGPT session: the later
video/edit stages can consume the stored files independently.

An import must match its request fingerprint, identify actual output bytes and pass media validation. Importing an
asset cannot silently replace an unrelated request. Worker dependencies remain isolated from the core runtime;
the core must not import large GPU/model libraries simply to validate a plan or print a dry run.

## Performances and sound

A speaking close-up needs a verified path that conditions motion on the selected performance or a separately
validated synchronization step. A generic image-to-video route is not enough. Include the selected audio hashes
and timing in the video fingerprint. Connector support for reference audio is a capability claim, not proof of
convincing acting: review the resulting scene for eyes, listening, expression, timing and mouth movement.

The fal reference route creates a source-length MP3 guide from selected speech, including the source in-point,
silent handles and any cross-cut trim. It binds that guide to `audio_urls` and the selected stills to `image_urls`.
The picture is a visual reference, not a promised first frame. The final mix uses original speech recordings.
API speaking outputs wait for inspection and explicit import; accepting reference audio is not proof of accurate
Mandarin or lip synchronization. Both the guide's recipe and original performance hashes are retained.

The T01 calibration required a separate Sync 3 pass through fal: Seedance's native speech did not preserve the
selected phrase timing in either of two takes. Treat synchronization as explicit finishing of the existing clip,
with its own price, job and review; do not silently switch providers or regenerate the scene. An import's
`processing` chain binds the retained source, finishing outputs and audio references by SHA256 while preserving
the original generation identity. The final mix uses the original selected recording. This keeps the four model
selections unchanged and makes any extra paid processing visible.

Keep dialogue, score, ambience and effects as editable stems. Use actual audio sample rates and measured durations;
preserve original subtitle spelling when pronunciation controls alter synthesized text. Music generation supplies
cue material, which still needs editorial placement, restrained dynamics, transitions and listening review.

The film's orchestral palette develops with the drama: intimate human-scale sound, wind and wood during ascent,
low percussion through the storm, expanded sheng/strings/plucked instruments at the celestial threshold, sudden
absence at waking, and a restrained return at departure.

## Assets, attempts and budgets

Retain originals and explicit takes. Every accepted asset records content hash, input fingerprint, requested route,
reported model/revision when available, effective settings, source job ID, measured media metadata and cost evidence.
An expiring download URL is a transport detail, not the permanent asset identifier.

```text
planned -> submitting -> running -> succeeded
                     \-> outcome_unknown
agent request -> waiting_for_asset -> succeeded
known failure -> failed -> explicit new take
```

Persist intent and reserve an estimate before submission. Save an accepted remote ID before polling. Resume by
polling known jobs or reusing matching accepted assets. A lost response or download failure must not cause another
paid submission. Without provider idempotency/reconciliation, exactly-once submission cannot be guaranteed; an
ambiguous outcome stops for reconciliation. No automatic paid retry loops or cross-model fallback.

Changing a frame invalidates dependent clips; changing a selected performance invalidates its synchronized shots,
captions and mix; moving a music cue changes the edit without regenerating its audio. Preserve unrelated assets.

Budgets keep Gemini USD, fal USD, Runway credits and local compute separate. ChatGPT image request counts bound
tool usage; they are not a verified monetary price. Unknown costs remain unknown. Before a production pass,
produce a complete estimate for generated source durations, handles, takes, images, speech, music, synchronization,
review, rendering and storage. A video-only number is not an all-in film budget.

## Implementation and acceptance

Build the smallest complete path: validate the pilot scene plan, prepare references and performances, route asset
requests, retain job/receipt state, import accepted media, render the cut, and inspect the resulting scene.

Required checks include invalid capability/reference/duration refusal before spending; silent and multi-speaker
scenes; selected-audio requirements; agent export/import and unattended rejection; accepted-job resume without
resubmission; separate budget units; measured audio fit; selective invalidation; and a real FFmpeg export from
offline fixtures. Human review still decides whether acting, continuity, dramatic progression and sound meet the
film's ambition. Passing tests or model scores does not certify studio quality.

The [pilot](../films/tianmu/PILOT_PLAN.md) is a continuous 90-second scene progression, not a trailer. It validates
the human-to-dream transition; celestial crowds, storm action, and the full film's pace need their own review.

## Code references

- [StoryVid model registry](https://github.com/zwangab91/storyvid/blob/109ee66c04ba0da72d57513956399214c16f19cd/paperwing/models.toml),
  [Gemini transport](https://github.com/zwangab91/storyvid/blob/109ee66c04ba0da72d57513956399214c16f19cd/paperwing/genai.py),
  and [fal transport](https://github.com/zwangab91/storyvid/blob/109ee66c04ba0da72d57513956399214c16f19cd/paperwing/fal.py).
- [Cinema local image worker](https://github.com/zwangab91/cinema/blob/claude/hopeful-brahmagupta-b7oely/studio/stills.py),
  [voice worker](https://github.com/zwangab91/cinema/blob/claude/hopeful-brahmagupta-b7oely/studio/voice.py),
  and [timeline](https://github.com/zwangab91/cinema/blob/claude/hopeful-brahmagupta-b7oely/studio/timeline.py).
