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

## Moving-shot handoff

The first dialogue submission exposed a provider constraint: Runway accepts a reference image with selected
reference audio, but not an exact start frame with that audio. The runtime now marks the selected-audio path as
`image_mode: reference`; identity/composition are references, and the returned opening pose needs review.

After correcting that request and uploading the reference image, the connected account rejected the first
moving shot for insufficient credits. No video job was submitted. Account balances, private media locations,
upload URLs and provider job identifiers are retained in the private production workspace, not this repository.

The eleven planned ambience/Foley inputs are still missing. The storyboard report lists them explicitly;
final rendering continues to require those files and moving video clips. The preview is not evidence of
successful lip synchronization, oar/water motion or final sound design.

## Resume

Restore generation availability for the selected route, resolve its current price and native-unit budget,
then submit the recorded dialogue-reference request. Reuse the accepted images and audio rather than
regenerating them. Inspect the first moving dialogue performance before dispatching the remaining pilot shots.
Complete Foley and sound review, then test the 90-second scene before expanding production to the full screenplay.
