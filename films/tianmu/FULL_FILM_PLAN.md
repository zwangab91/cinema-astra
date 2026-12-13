# Full-film production plan

Updated 2026-12-13. This is the executable editorial plan for a 12:30 film, not a completed film.
The [manifest](film.json) and [shot worksheet](film_shots.csv) expand the
[screenplay](SCREENPLAY_ZH.md) into 130 cuts across fourteen scenes. One cut is an intentional one-second
flashback to the opening footage; the remaining 129 cuts require distinct moving sources.

The story follows a man who leaves court while still hoping to be recalled, experiences an extraordinary
invitation in a dream, and finally chooses his own departure. The dream is played through physical actions:
landing a boat, choosing a path, climbing, taking shelter, accepting a companion's hand and losing that contact.
Only three poem excerpts are spoken. Their combined slots occupy 27.5 seconds of the 750-second edit.

## Coverage and pacing

| Scene | Timeline | Cuts | Dramatic turn |
| --- | --- | ---: | --- |
| S01 · Court | 00:00–01:10 | 13 | Waiting for a summons becomes dismissal |
| S02 · Palace gate | 01:10–01:40 | 6 | A rider enters where Li Bai no longer belongs |
| S03 · Waterside inn | 01:40–03:00 | 18 | His question about a letter reveals unfinished hope |
| S04 · Guest room | 03:00–03:20 | 3 | A roof drip carries the cut into the dream |
| S05 · Mirror Lake | 03:20–04:30 | 11 | An impossible mountain emerges beyond familiar ridges |
| S06 · Shan Stream | 04:30–05:20 | 8 | He leaves the boat and chooses the stairs |
| S07 · Mountain ascent | 05:20–06:35 | 12 | Wonder gives way to physical difficulty |
| S08 · Storm gorge | 06:35–07:30 | 8 | The route behind floods; the way ahead ends at stone |
| S09 · Stone threshold | 07:30–08:15 | 7 | Shelter becomes a doorway into another world |
| S10 · Celestial terraces | 08:15–09:55 | 17 | He declines habitual deference and chooses the open view |
| S11 · Dream breaks | 09:55–10:30 | 6 | Reaching for a hand becomes grasping the waking mat |
| S12 · Dawn room | 10:30–11:25 | 11 | He releases the mat and prepares to leave |
| S13 · Farewell | 11:25–12:10 | 7 | He answers the possibility of another court summons |
| S14 · Road | 12:10–12:30 | 3 | He lets a rider pass and continues on his own road |

Durations remain editorial targets until the performances and motion have been reviewed. Timing changes must
come from coverage or the edit; do not stretch speech, repeat a landscape loop or hold a frame to reach 12:30.
Delivery is 1920×1080 at 24 fps; the current Seedance sources are 1280×720. Upscaled delivery is not native 1080p.

## Reuse and continuity

The existing 90-second pilot occupies **02:35–04:05**. Its sixteen shot IDs, selected image prompts, performances,
music and local speech timing remain unchanged. The private full-film plan reuses all **44 accepted assets**:
the supplied concept, 21 generated images, seven speech recordings, two music cues and thirteen moving clips.
T02 and T04 still need selected-recording lip synchronization. T03 needs its indigo-costume correction followed
by synchronization; its older moving take remains available only for the labeled rough cut.

F11 uses `source_shot: A05`, taking one second from the actual palace sleeve insert. It makes no second video
request. Its source hash and in-point are recorded in the render report. This deliberate memory cut is the only
planned repeated picture. Timeline shifts normalize insignificant floating-point timing differences while
preserving original provider job IDs, receipts and reservations.

Identity and geography references precede dependent images. The five new environment references establish the
palace, stream lodging, mountain, gorge and celestial realm. Two additional character references establish the
attendant and silent celestial host. The existing Li Bai, friend, inn, room and lake references remain in use.

Costume and props have explicit transitions: clean palace robe to worn travel linen; cup and bundle set down
before sleep; dream clogs and boat appear at the dream cut; a found staff assists the climb, is stowed to free
both hands, breaks in the storm and is left at the threshold. The waking palm is uninjured and ordinary cloth
shoes return on the morning road. The immortal's invitation remains voluntary and humane.

## Remaining production quantities

All 93 images beyond the pilot are selected, including one added handhold-continuity frame: five locations,
two characters and 86 keyframes through the last road. **No planned image requests remain.**
Sixteen additional image attempts retained corrections to characters, props, geography, the boat hull, footwear,
hand continuity, rider direction and unwanted figures or gestures. The moving-video quantities have not yet
changed. All 32 speech recordings and fourteen music sources are saved, and the two longer ambience beds are
prepared. Listening and performance review remain pending. The remaining sound work is forty new source designs.

| Asset | Full plan | Current remaining work |
| --- | ---: | ---: |
| Generated reference/keyframe images | 114 | Sources complete; moving continuity review remains |
| Distinct moving sources | 129 | 113 new sources, plus the T03 correction |
| First-pass generated video duration, including handles | 1,007 s | 885 s, plus the T03 correction |
| Selected Mandarin performances | 32 | Sources complete; listening and pronunciation review |
| Visible-dialogue cuts | 28 | 24 new cuts, plus three pilot cuts needing finishing |
| Chinese orchestral music cues | 14 | Sources complete; listening and final mix review |
| Sound events in the edit | 59 | 40 new source designs; the two existing-ambience extensions are complete |

The 59 sound events reference 51 unique files. Forty new effects/ambiences have a preliminary total of 440
generated source seconds. Longer environmental beds use documented edits of loopable sound; picture and speech
are not looped. Existing inn and lake ambience can supply the two longer beds without another generation.

The image route remains ChatGPT's built-in generator. Video remains fal Seedance 2.5, with image-to-video for
non-speaking coverage and reference-to-video for visible dialogue. Existing voices and score routes remain
Runway Gemini TTS and Lyria so new audio can match the retained pilot. Sync 3 finishing uses the selected timed
recording where reference-mode generation changes speech timing. Every generated result remains subject to
identity, anatomy, wardrobe, action, timing and listening review before acceptance.

## Working cost quantities

These are planning calculations from the pilot's 2026-12-13 price evidence, not a fresh quote or a funded budget.
Account discounts, actual invoices, billing rounding and future prices are not confirmed.

| Remaining work | Working list-price calculation |
| --- | --- |
| 113 first-pass Seedance sources at 720p | About **$411.26**, extrapolating the pilot input formula to 885 source seconds |
| T03 five-second costume correction | About **$2.33** from its rejected request quote |
| 27 potential Sync 3 finishes, 184 source seconds | **$24.53** at $8/minute if billed exactly by duration; **$216** if reserving a full minute per request |
| 40 new sound sources, 440 seconds | About **$0.88** at the pilot's $0.002/second rate |
| Remaining images | No planned requests; any later corrections use separately recorded session units, without an inferred dollar conversion |

The 25 additional speech recordings and twelve additional music sources are already saved. Their combined
listed usage was 73 Runway credits; actual invoice amounts are not independently confirmed.

Thus the listed fal first passes and sound, including the stated finishing scenarios, total roughly **$439–$630**
before discounts and additional retakes. This is not an upper bound or an all-in price. Keep actual charges,
conservative reservations and contingency separate; do not treat the CLI's partial historical subtotal as a
completion budget.

## Execution state

The public manifest disables generation and omits unverified paid-unit budgets. This is the repository's safe
default, not a new creative approval checkpoint. The user has authorized continued production and routine
correction. Keep the active pilot plan and its journal until its remaining dialogue shots are finished, then
use the full-film plan with the same accepted media and provenance.

Fal rejected the pending finishing batch with `balance_exhausted` before any of its three jobs started. Credit
funding is an external prerequisite for further fal work. Do not resubmit completed jobs, poll billing readiness,
change accounts or retry rejected work until the owner reports that credits have been added. Independent image,
audio, editorial and code preparation can continue within the existing authorization.

Local input preparation is complete for all 113 new Seedance sources, including 24 timed speech guides. Their
image/audio hashes and native endpoint arguments are retained without remote URLs, uploads or submissions.
The attempt journal and spend ledger are unchanged; these prepared inputs are not billed or running jobs.

Final delivery still requires all missing media, natural Mandarin and synchronization review, a continuous
picture/sound review, subtitle checks, final loudness and frame-count checks, and a playable master with retained
stems and provenance. The pilot motion rough cut and a separate 12:30 unfinished story reel are now playable.
The story reel combines 90 seconds of pilot motion with 660 seconds of labeled still keyframes; it is a timing
and story review export, not the completed moving film. All speech/music sources are included, while its report
lists the 47 sound events affected by forty missing source files. Its exact 18,000-frame decode and measured
−2.8 dBFS true peak pass the technical review checks; listening and continuous performance review remain pending.

The current audio edit preserves a 750-second film target. D24 has a two-second slot inside the same three-second
shot; the final music cue uses 27.5 seconds to fit its returned source and leave the last footsteps exposed.
All 32 speech recordings pass measured slot checks. Timed Chinese/English caption files are retained privately.
The current selection contains 174 assets and preserves all 44 accepted pilot assets. All 114 generated reference
and keyframe images are selected alongside the supplied concept. The final fourteen cover dawn, farewell and the
open road. A short rest under the ruined eaves is included in B03 without changing its duration or any spoken
performance; J02's rear three-quarter coverage preserves the rider's uphill approach from behind Li Bai.
