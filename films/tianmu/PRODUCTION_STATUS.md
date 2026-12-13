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

One Seedance 2.5 reference-to-video request completed through the connected fal account. It reused the selected
T01 image and D15 performance, with a source-length timed audio guide. The returned file is approximately
8.04 seconds, 1280×720, 24 fps, with audio. Its exact request was quoted at $3.71718 list price before account
discounts; the invoice amount is not independently confirmed. It is a retained review take, not an accepted
final-edit clip. The other fifteen pilot moving shots remain ungenerated.

Sampled frames retain the composition, lantern lighting, seated eyeline and props, with restrained facial motion.
Signal-level audio analysis found first-phrase activity around 0.78–1.72 seconds, versus 1.91–2.96 seconds in the
selected guide. Later activity occurs around 3.9–4.8 seconds in both. The supplied timing was therefore not
preserved closely enough to assume synchronized replacement with the selected recording. These measurements
do not verify the Mandarin words, voice identity or phoneme-level lip sync. Listening review remains pending.
The runtime keeps the output in `waiting_for_asset` for explicit review/import rather than accepting it on API
success. Account balances, private media locations, upload URLs and job identifiers remain outside Git.

The eleven planned ambience/Foley inputs are still missing. The storyboard report lists them explicitly;
final rendering continues to require those files and moving video clips. The preview is not evidence of
successful lip synchronization, oar/water motion or final sound design.

## Resume

The active video plan uses fal Seedance 2.5. Review the retained first take and correct its phrase timing or
validate a separate synchronization step before bulk dialogue generation. Do not rerun the completed request
to fetch it: its original file, submission key and returned job ID are retained. Reuse accepted images/audio.
Refresh exact request prices and expand the bounded calibration budget only for an intentional production pass.
Complete Foley and sound review, then test the 90-second scene before expanding production to the full screenplay.
