# Tianmu film development package

A Mandarin dramatic fantasy film inspired by Li Bai's 《梦游天姥吟留别》, targeting 12:30 within the requested
10–15 minutes. Photorealistic CGI joins physical human spaces to an extraordinary dream; dialogue, performance,
action, and sound carry the film. Only three selected poem excerpts are spoken.

**In production.** A 90-second moving rough cut with dialogue, score, ambience and Foley is retained alongside a
12:30 unfinished story reel. The latter combines that footage with 660 seconds of visibly labeled still keyframes;
it is not the finished moving film. Three pilot dialogue shots still need finishing; further fal generation requires an account
credit top-up. The full-film manifest now covers 130 cuts in 12:30; durations remain editorial targets. The executable
pilot and full-film plan accompany the editorial material. Generated media is excluded from Git, and the example manifests have
generation disabled by default.

All 32 Mandarin performance sources and fourteen music sources are now saved, along with all 93 new reference and
keyframe assets beyond the pilot. The project has 174 selected assets; all 114 planned image requests are complete.
Timing and pilot-reuse checks pass; listening, motion, sound effects and the final edit remain in production.
Both review exports are playable. The full story reel contains all selected speech and music, bilingual captions
and separate stems; forty sound sources and the remaining motion are still pending.

| Read | Purpose |
| --- | --- |
| [Mandarin screenplay](SCREENPLAY_ZH.md) | Complete 14-scene dramatic draft, with scene durations and stable spoken-line IDs |
| [Mandarin / English caption list](DIALOGUE_EN.md) | All 32 spoken lines, including three verse excerpts, plus the nonspoken time-change intertitle; not timed subtitles yet |
| [90-second pilot plan](PILOT_PLAN.md) | Farewell → guest room → dream lake; 16 shots, sound direction, assets, acceptance criteria and preliminary video quantities/costs |
| [Pilot shot worksheet](pilot_shots.csv) | 90 seconds in the cut, 122 planned source seconds including handles, before retakes |
| [Executable pilot](pilot.json) | Validated scene manifest with image, clip, performance, music and required sound requests |
| [Full-film production plan](FULL_FILM_PLAN.md) | Complete coverage, pilot reuse, continuity, remaining quantities and cost assumptions |
| [Executable full film](film.json) | 750-second manifest with 130 cuts, 129 distinct video sources, 32 performances and 14 music cues |
| [Full-film shot worksheet](film_shots.csv) | Cut in/out points, source lengths, frame references, dialogue and actions |
| [Production status](PRODUCTION_STATUS.md) | Completed storyboard pass, observed provider constraints, remaining work and resume steps |
| [Adaptation notes](ADAPTATION_NOTES.md) | Source fidelity, invented material, register, continuity and editorial intention |
| [Complete source poem](SOURCE_POEM.md) | The full Chinese source text, retained separately from spoken film dialogue |

The [creative brief](../../docs/TIANMU_CREATIVE_BRIEF.md) describes the agreed direction.
The [multi-model design](../../docs/PIPELINE_DESIGN.md) explains the architecture; the
[runtime guide](../../docs/RUNTIME.md) covers the implemented CLI and its remaining production checks.

The current video provider is fal.ai, using Seedance 2.5 with image/audio references for visible dialogue and
image-to-video for other shots. All pilot motion sources are retained; thirteen shots are selected for the edit. The executable
dry-run identifies four unpriced speaking clips; a complete production budget still needs sound, finishing,
review and infrastructure costs.
