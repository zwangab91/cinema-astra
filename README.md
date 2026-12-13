# cinema-astra

AI Film Studio with Astra. A scene-based pipeline for Chinese fantasy cinema, starting with Li Bai's
《梦游天姥吟留别》: photorealistic CGI, cinematic performances and lighting, and traditional Chinese orchestral scoring.

The film is planned through scenes, actions, dialogue, coverage, and an edit. Selected poem passages enter at
dramatic turns. Speech does not determine every shot's duration.

## Film development

- [Tianmu screenplay and pilot package](films/tianmu/README.md): 14-scene Mandarin screenplay targeting 12:30,
  English captions, source notes, and a 90-second farewell-to-dream pilot with 16 shots.
- [Creative brief](docs/TIANMU_CREATIVE_BRIEF.md): dramatic and visual direction.
- [Pipeline design](docs/PIPELINE_DESIGN.md): four model routes, asset provenance, resume behavior, and native-unit budgets.

The screenplay and planning documents are available. Runtime implementation is in progress; this draft does not
contain a completed film or authorize a production spend.

## Reference implementations

[StoryVid](https://github.com/zwangab91/storyvid) supplies examples of Gemini/fal requests and cost accounting.
[Cinema](https://github.com/zwangab91/cinema/tree/claude/hopeful-brahmagupta-b7oely) supplies examples of local FLUX,
Qwen3-TTS, audio processing, and editing. **cinema-astra is the development and publication repository for this project.**
