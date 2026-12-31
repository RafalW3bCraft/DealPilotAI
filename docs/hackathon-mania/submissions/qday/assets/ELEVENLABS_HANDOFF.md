# ElevenLabs generation handoff — connected plugin only

The operator explicitly selected the connected ElevenLabs plugin and declined
an API-key fallback. Connection permissions confirm text-to-speech and flows
scopes, but no ElevenLabs generation tools are exposed in this session.
Reattaching the plugin did not change that. No speech call, credit use or audio
file is claimed. `narration-generation.json` records this exact blocker.

When the plugin generation tools are available in an active session:

1. Read the exact `NARRATION.txt` and preserve its qualifications.
2. Use the plugin's actual voice-list capability; select a clear general-purpose
   English narrator from returned voices, without imitation or a memorized ID.
3. Use the documented speech-generation capability with one take, a calm natural
   pace around 145 words/minute and the multilingual-v2 model where supported.
   Inspect actual tool arguments before calling; do not invent them.
4. Verify the returned flow/generation reaches completed, and download the actual
   generated audio to `narration.mp3` in this assets directory. Do not save signed
   download URLs, access tokens or private account metadata in public files.
5. Record actual voice/model/generation IDs, provider, script SHA256, audio SHA256,
   measured duration and cost/credits if returned. Never invent missing metadata.
6. Listen/review for pronunciation, completeness and silence/clipping. Replace
   `narration-draft.srt` timing with actual aligned timings; its current estimates
   are not word alignment from audio.
7. Refresh the asset manifest and assemble/review the final 2–4 minute recording.
   Script/audio alone are not a recorded end-to-end Aevum demonstration.

The narration text is ready. The MP3 is intentionally absent until a real
provider generation succeeds. No placeholder/synthetic local TTS is represented
as ElevenLabs output.
