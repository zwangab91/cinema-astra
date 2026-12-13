# Tianmu film development package

A Mandarin dramatic fantasy film inspired by Li Bai's 《梦游天姥吟留别》, targeting 12:30 within the requested
10–15 minutes. Photorealistic CGI joins physical human spaces to an extraordinary dream; dialogue, performance,
action, and sound carry the film. Only three selected poem excerpts are spoken.

**In production.** A 90-second storyboard preview with timed generated performances has been exported privately;
moving-shot and sound review remain pending. Full-film durations are still editorial targets. The executable
pilot accompanies the editorial material. Generated media is excluded from Git, and the example manifest has
generation disabled by default.

| Read | Purpose |
| --- | --- |
| [Mandarin screenplay](SCREENPLAY_ZH.md) | Complete 14-scene dramatic draft, with scene durations and stable spoken-line IDs |
| [Mandarin / English caption list](DIALOGUE_EN.md) | All 32 spoken lines, including three verse excerpts, plus the nonspoken time-change intertitle; not timed subtitles yet |
| [90-second pilot plan](PILOT_PLAN.md) | Farewell → guest room → dream lake; 16 shots, sound direction, assets, acceptance criteria and preliminary video quantities/costs |
| [Pilot shot worksheet](pilot_shots.csv) | 90 seconds in the cut, 122 planned source seconds including handles, before retakes |
| [Executable pilot](pilot.json) | Validated scene manifest with image, clip, performance, music and required sound requests |
| [Production status](PRODUCTION_STATUS.md) | Completed storyboard pass, observed provider constraints, remaining work and resume steps |
| [Adaptation notes](ADAPTATION_NOTES.md) | Source fidelity, invented material, register, continuity and editorial intention |
| [Complete source poem](SOURCE_POEM.md) | The full Chinese source text, retained separately from spoken film dialogue |

The [creative brief](../../docs/TIANMU_CREATIVE_BRIEF.md) describes the agreed direction.
The [multi-model design](../../docs/PIPELINE_DESIGN.md) explains the architecture; the
[runtime guide](../../docs/RUNTIME.md) covers the implemented CLI and its remaining production checks.

The current video provider is fal.ai, using Seedance 2.5 with image/audio references for visible dialogue and
image-to-video for other shots. Inspect the first moving performance before expanding generation. The executable
dry-run identifies four unpriced speaking clips; a complete production budget still needs sound, finishing,
review and infrastructure costs.
