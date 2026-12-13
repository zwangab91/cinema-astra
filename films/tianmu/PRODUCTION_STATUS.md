# Tianmu pilot production status

Updated 2026-12-13. This records an actual production pass, not completion of the film.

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

The other fifteen pilot moving shots and eleven planned ambience/Foley inputs are still missing.
The storyboard report lists missing audio explicitly;
final rendering continues to require those files and moving video clips. The preview is not evidence of
successful lip synchronization, oar/water motion or final sound design.

## Resume

The active video plan uses fal Seedance 2.5, with the finished second T01 take selected. Review its six-second
delivery before scaling visible-dialogue work. Do not rerun completed requests to fetch them: original files,
submission keys and returned job IDs are retained. Reuse accepted images/audio and the finished T01 source.
Refresh exact request prices and expand the bounded calibration budget only for an intentional production pass.
Complete Foley and sound review, then test the 90-second scene before expanding production to the full screenplay.
