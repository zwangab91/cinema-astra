# Tianmu production status

Updated 2026-12-13. This records an actual production pass, not completion of the film.

**Current deliverables:** a labeled 90-second moving rough cut and a 12:30 unfinished story reel containing
that footage plus 660 seconds of still keyframes. The completed moving film remains in production.
The private project has 174 selected assets: 115 images, 32 Mandarin performances, thirteen moving clips and
fourteen music sources. All 44 accepted pilot assets remain reusable. All 114 planned image requests are complete,
alongside the supplied concept. Forty new sound sources, 113 new moving sources and three unfinished pilot dialogue shots remain. Fal generation is still
blocked by exhausted credits; no billing retry is running. The sections below retain the production history.

The 90-second storyboard preview has been exported at 1920×1080, 24 fps with sixteen selected shot images,
seven generated Mandarin performances, two generated music cues and bilingual review captions. Its picture
is still imagery and visibly marked **STORYBOARD PREVIEW**. The 10–15 minute moving film is not finished.

The pass used 21 initial images and three retained corrections. The corrections addressed a character swap,
an incorrect conversational eyeline and room props moving between angles. The selected shot images are
1672 pixels wide and 940–941 pixels high; 1080p is the review delivery size, not their native resolution.
Image generation used ChatGPT's built-in tool, which did not report a backend model identity.

All seven measured dialogue/verse recordings fit their original editorial slots without speeding up speech.
The two music sources are each approximately 30.77 seconds, with shorter selections in the edit. Four separate
audio stems and Chinese/English subtitle files are retained. The preview's measured integrated loudness is
−23.8 LUFS and true peak is −4.3 dBFS. These measurements do not establish natural acting, pronunciation or
subjective mix quality; listening review remains pending.

## Moving-shot test

The first dialogue submission exposed a provider constraint: Runway accepts a reference image with selected
reference audio, but not an exact start frame with that audio. The runtime now marks the selected-audio path as
`image_mode: reference`; identity/composition are references, and the returned opening pose needs review.

After correcting that request and uploading the reference image, Runway rejected the first moving shot for
insufficient credits; no Runway video job was submitted. The owner then selected fal.ai using its separate credits.

Two Seedance 2.5 reference-to-video requests completed through the connected fal account. Both reused the selected
T01 image and D15 performance through a source-length timed audio guide. Each returned approximately 8.04 seconds
at 1280×720, 24 fps, with audio. Each exact request was quoted at $3.71718 list price before account discounts;
invoice amounts are not independently confirmed. Both original takes are retained.

The first take drifted from the friend's indigo outer robe to gray and moved the first phrase earlier. The second
retained the indigo robe but still changed phrase timing despite explicit prompt timestamps. Independent Mandarin
transcription matched the words “你留个去处，若有信来” in the selected guide and second take. Its word timestamps placed
the first phrase approximately 0.78–1.00 seconds early and the second 1.06–1.10 seconds late. ASR timestamps are
estimates; they do not measure mouth accuracy or acting quality.

A separate `fal-ai/sync-lipsync/v3` pass used the second take and selected timed guide. Returned audio had 0.9991
sample correlation with that guide at zero offset, confirming close preservation of its audio timing. Frames
sampled once per second show the intended speech windows and a quiet reaction afterward, with the indigo robe,
composition, lantern lighting and props retained. The final source uses the original D15 WAV at the intended
offset without speeding it up. It is imported as the first moving pilot candidate, with an exact six-second,
144-frame review cut. Listening review and detailed performance approval remain pending; this is not a guarantee
of phoneme-level lip synchronization.

The imported asset records both the Seedance source job and the Sync 3 finishing job, hashes of their inputs and
outputs, and the final audio replacement. Import validates this chain rather than treating the modified file as
an untouched Seedance output. Sync 3's listed rate is $8/minute; a conservative $8 reservation was retained because
request-specific pricing and billing rounding were unavailable. Two short transcription checks each retain a
$0.008 reservation. These reservations are separate from the video quotes and are not confirmed charges.
Account balances, private media locations, upload URLs and job identifiers remain outside Git.

## Moving pilot continuation

After the owner explicitly resumed the goal, all fifteen remaining pilot motion jobs completed through fal.
Their combined request estimate was $52.98426 before account discounts: exact for the three reference-mode inputs,
approximate for the twelve image-to-video inputs. Actual invoice amounts remain unconfirmed. Along with the two
earlier T01 takes, seventeen Seedance results are retained. No completed job was resubmitted to recover its file.

All eleven planned ambience/Foley sources were generated with `elevenlabs/sound-effects/v3` through fal and
prepared for the edit. The listed rate was $0.002 per generated second, totaling $0.20 for 100 source seconds.
Loopable lake ambience was extended for its editorial bed; no video or speech was looped or stretched. Original
audio, edited files, request provenance and separate dialogue/music/ambience/effects stems are retained.

Source samples from every new shot were inspected for character, costume, props and action progression. Twelve
new non-speaking shots were selected, bringing the moving selection to thirteen. The three new speaking shots
remain review-only. T03 changed the friend's indigo outer robe to gray; its corrective request retains the same
keyframe with explicit costume direction. T02 and T04 require selected-recording synchronization.

The first finishing batch—two Sync 3 passes and the T03 costume retake—was definitively rejected with HTTP 403,
`balance_exhausted`. None of those three jobs started, and their unused reservations were released. The connected
fal account needs credits before further uploads or generation. The account's credits panel has been shown;
there is no automatic retry, account change or purchase.

A 90-second, 1920×1080, 24 fps **MOTION ROUGH CUT** now uses all sixteen moving sources with all planned pilot
audio present. Its report explicitly identifies T02, T03 and T04 as review-only, including the older T03 take
while its correction is pending. Rendering a rough cut does not accept these takes or create a final master.
The full 10–15 minute film remains unfinished.

## Resume

The complete [full-film manifest](film.json) now validates at 750 seconds, with 130 editorial cuts, 129 distinct
moving sources, 114 image requests, 32 performances, 14 music cues and 59 sound events. Its 90-second pilot segment
is placed at 02:35 without changing the local timing or generation inputs. All 44 accepted pilot assets pass the
full-film reuse check. The one-second celestial flashback reuses A05's actual footage through `source_shot`.

Testing exposed floating-point drift when moving dialogue later in the edit. Offsets now normalize to nanosecond
precision, with lookup compatibility for old journal entries; original job IDs, receipts and spend records remain
unchanged. Regression coverage also verifies direct flashback reuse without a new generation. All 46 tests pass.
The [production plan](FULL_FILM_PLAN.md) records remaining quantities and explicitly provisional cost scenarios.
These are preparation results; no additional full-film video has been generated.

## Full-film image production

Image work continued independently of the fal credit block using ChatGPT's built-in generator. Fourteen new
assets are selected: the palace, creek, mountain, storm gorge and celestial location references; the attendant
and female celestial host; and seven keyframes covering the opening court scene. These are still images, not
additional moving footage.

Eighteen new image generations include four retained corrections. The storm and celestial references were
cleaned of unwanted actors; the celestial host received an explicit distinct female identity after an incorrect
first result; and the parcel was closed so its manuscripts can be revealed during the moving action. Original
outputs, corrected files, reference hashes, tool directions and image-edit processing chains are retained.
The tool still reports no backend model identity.

The selected new images are 1672×941. Identity, wardrobe, screen direction, location geometry, hands and prop
state were inspected. The private full-film project now reuses 58 accepted assets, including all 44 from the
pilot; 78 planned image requests remain. The image ledger records 42 total session requests, including earlier
and current corrections. These counts are not dollar charges. No further fal upload or generation was attempted
while the balance block remained unresolved.

## Continuing production

All 32 Mandarin performance sources and all fourteen music sources are now retained. The 25 new speech requests
keep Charon for Li Bai and Fenrir for the friend, with Orus for the attendant. The new inn, waking and farewell
lines have individual acting directions. Measured speech totals 77.76 seconds, including 21.32 seconds across
the three selected poem excerpts; the rest of the film is planned as acted and physical action, not narration.

Every selected recording fits its editorial slot without time stretching. D24's slot increased from 1.6 to 2.0
seconds inside its unchanged three-second shot. Full-film Chinese and English subtitles now use the measured
recording durations. This timing check does not establish pronunciation, natural acting or phoneme-level lip
sync; transcription and listening review remain pending.

The twelve new orchestral sources range from approximately 27.85 to 30.77 seconds. The final cue uses 27.5 seconds
of its actual source, leaving the last footsteps exposed. One music submission returned HTTP 502 without a task
ID. Recovery checked recent assets and the eleven known successful charges, then repeated the unchanged request
once with the connector's default duplicate protection. Its recovered task, original error and final source are
retained under the same local request. No completed music source was deliberately regenerated.

The 25 speech and twelve music requests use a combined listed 73 Runway credits; actual invoice amounts are not
independently confirmed. New video and effects still use fal. Its credit block was not retried or bypassed.

Existing loopable inn and lake recordings now also supply exact 80-second and 70-second scene beds, with original
files, hashes and editing commands retained. These are ambience extensions, not picture or speech loops.
The private full-film project has 95 accepted assets and preserves all 44 pilot assets. Forty additional sound
sources, 78 images, 113 new moving sources and the three unfinished pilot dialogue shots remain. Final sound,
performance, continuity and continuous-playback review remain outstanding.

## Keyframes through the ascent

A further thirty keyframes are selected, covering the palace departure, inn opening, lake reveal, stream landing
and mountain ascent through dusk. They used 35 built-in image generations, including five retained corrections:
an unintended inn toast, an alpine snow peak, an incomplete boat hull, a misplaced lodging and unwanted people
in the bird cutaway. The selected replacements preserve the intended action, physical setting and cast.

New references use the retained pilot boat and wooden clogs, then carry the found staff into the ascent. Both
hands are free in the climbing frame because the staff is attached to the bundle. The final ascent image changes
to cool post-sunset light. A brief rest beneath the ruined lodging's eaves is now explicit in shot B03 and the
screenplay before Li Bai hears the call from the creek; scene and film durations are unchanged.

All thirty selected files are 1672×941. Original files, exact tool arguments, actual reference hashes, selected
file hashes and the five correction chains are saved privately. The image tool still reports no backend model
identity. The ledger now records 77 total image requests, a session usage count rather than a dollar charge.
These selections remain subject to moving performance and continuity review; the foot-testing source is wider
than its originally planned insert, so final foot-contact readability must be checked in the motion edit.

The 750-second manifest validates, all three private full-film plans select the same 125 intact assets, and the
44-asset pilot reuse audit passes. An isolated reconstruction of the editorial manifest matches the saved public
manifest after aligning six ungenerated shots' framing directions with their refined image descriptions.
No new fal upload, moving generation or effect generation was attempted during this pass.

## Storm and stone threshold

Fifteen more keyframes now cover the wind, flooded retreat, ledge crossing, narrow fissure, shelter, broken staff
and opening into the celestial realm. Sixteen image generations include one retained correction, removing
unrequested buildings and a new hand injury from the rain insert. The selected frames carry the wooden clogs,
single staff and single bundle through the sequence. The bundle moves forward during the ledge crouch and stays
against his chest through the fissure and shelter; the screenplay and shot actions now match that progression.

The narrow slit of warm light precedes the full realm reveal. A broken staff half is set down before the crossing,
leaving Li Bai's hands empty. All fifteen selected images are 1672×941. Exact requests, source originals, reference
hashes and the correction chain are retained privately. The image ledger records 93 session requests, not dollar
charges; the backend image model identity remains unreported.

All three private full-film plans select the same 140 intact assets, including all 44 pilot assets. Thirty-three
image requests remain. The 750-second manifest and its shot worksheet match an isolated reconstruction. No new
moving footage or effects were generated; the fal credit block remains unresolved. The still selections require
motion and continuous-playback review before a final film can be delivered.

## Celestial realm and waking transition

Twenty more keyframes cover the bridge, pavilion, bird-drawn chariot, tiger and se zither, the host's invitation,
Li Bai's choice of the open view, their brief companionship, the dissolving realm and his first waking moment.
One additional image preserves the light handhold in F17 and G01 instead of resetting those shots to the earlier
walking pose. The manifest now has 114 image requests; its 130 cuts, 129 distinct moving sources and 750-second
duration are unchanged.

The pass used 24 image generations, with four retained corrections: naturalizing the guests' gestures around
the empty seat, restoring Li Bai's dream clogs, removing a misplaced dorsal hand scrape, and removing bedside
props that had moved into the waking close-up. The waking image retains candlelight from outside its frame.
The chariot wide includes the six established pavilion guests beneath the two birds and single chariot.

All twenty selected images are 1672×941. Exact tool arguments, source originals, reference hashes and processing
chains are retained. The image ledger records 117 session requests, not dollar charges. All three private plans
select the same 160 intact assets; all 44 pilot assets remain reusable. Fourteen image requests remain. Isolated
manifest and worksheet reconstruction passes. No additional moving footage or effects were generated, and
continuous performance and sound review remain outstanding.

## Dawn, farewell and the open road

The final fourteen planned images are selected. They cover the uninjured waking palm, ordinary morning conversation,
water pouring, packing, the friend's practical help, departure from the inn and the last road. The room retains the
bed, nearby cup and single floor bundle; ordinary cloth shoes replace the dream clogs, and the staff stays behind.

Sixteen image calls include two retained corrections: removing the friend from the doorway after he has already
entered, and turning the rider uphill to approach from behind Li Bai. J02's framing and camera now match that rear
three-quarter view without changing its action or duration. All fourteen selected images are 1672×941. Original
outputs, exact requests, actual reference hashes and correction chains are retained privately.

All 114 planned generated images are now selected, plus the supplied concept. The image ledger records 133 session
requests, including nineteen corrections across the whole project; this is not a dollar amount. The three private
full-film plans select the same 174 intact assets and preserve every one of the 44 accepted pilot assets. An isolated
reconstruction matches the 750-second manifest and shot worksheet. No new moving footage or effects were generated.
The still selections do not establish moving anatomy, horse gait, dialogue performance or continuous continuity.

The 113 new Seedance inputs are prepared offline against their selected image and performance hashes, including
24 source-length timed speech guides. They cover 885 source seconds. This preparation made no upload, quote,
account-readiness or generation request and left the attempt journal and spend ledger unchanged. Fresh pricing
and durable submission records are still required when funded production resumes.

## Full-length story reel

A separate 12:30 story reel now covers all 130 cuts. It uses 660 seconds of selected still keyframes and the
existing 90 seconds of pilot motion at 02:35–04:05. The picture continuously identifies the reel as unfinished,
with separate storyboard/motion labels. T02, T03 and T04 remain explicitly review-only; this export does not
accept them or substitute stills for the final moving film.

All 32 selected Mandarin performances and fourteen score sources are present, with 32 bilingual caption entries
and the time-change intertitle. Forty missing sound sources affect 47 planned sound events and are listed in the
report. Four separate full-length stems, the source selection, file hashes, exact assembly commands, caption
files and an offline assembly script are retained privately. The pilot's original files and stems are unchanged.

The exported H.264/AAC file measures 750.000 seconds, 18,000 decoded frames, 1920×1080 at 24 fps and 151,567,740
bytes. Its measured loudness is −25.8 LUFS, range 18.3 LU and true peak −2.8 dBFS; no extra gain adjustment was
needed. Twenty sampled frames and three full-size caption/intertitle frames were visually checked. Listening,
pronunciation, continuous acting, synchronization and final picture/sound review remain pending. The moving
sources are still native 1280×720; the delivery dimensions do not claim native 1080p motion.

Keep the goal active while completing independent editorial work. Once the owner reports adding credits, check
fal readiness, resume the explicitly rejected finishing work with retained provenance, and continue the full
screenplay. Do not poll account readiness or retry billed generation while the credit block remains unresolved.
Routine review and correction are authorized and do not require a user checkpoint. Reuse all saved media;
refresh request estimates for new work and keep charges separate from conservative reservations.
