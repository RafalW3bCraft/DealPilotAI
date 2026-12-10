# QDay presentation assets and capture checklist

All assets remain local until publication approval. Do not upload private test
logs or raw browser network traces. No genuine transaction image is supplied.
Do not claim a live Aevum/QDay TestNet payment settled from this package.

## Final demo video (assembled)

| Field | Value |
| --- | --- |
| Absolute path | `/home/watcher/work/DealPilotAI/docs/hackathon-mania/submissions/qday/assets/DealPilotAI-QDay-demo.mp4` |
| Duration | **168.96 s** (~2:49) |
| Resolution / fps | 1920×1080 @ 30 fps |
| Video | H.264 (libx264, yuv420p, CRF 18, `+faststart`), subtle Ken Burns |
| Audio | AAC from `narration.mp3` (edge-tts) |
| Size | ~26.8 MiB (28101932 bytes) |
| Voice | **edge-tts `en-US-AndrewNeural`** at rate `-5%` |
| Captions | Burned-in from `narration-aligned.srt` (DejaVu Sans); external SRT/VTT also present |
| Timeline | `demo-timeline.json` (cuts keyed to edge-tts cue boundaries) |

Companion audio/captions (absolute paths under the same `assets/` directory):

- `narration.mp3` — edge-tts output (168.96 s, 48 kb/s)
- `narration.wav` — PCM 16-bit copy of the same take
- `narration.vtt` — edge-tts subtitle export
- `narration.srt` / `narration-aligned.srt` — SRT aligned to that audio
- `NARRATION.txt` — source script (exact wording used)

Scope of the video: local-test storefront/wallet/invoice/order stills plus
editorial cards. It demonstrates prepared local evidence and architecture —
**not** an on-chain TestNet settlement or operator-deployed router receipt.
Next verification steps remain: operator deployment, activation review, and a
genuine TestNet invoice payment.

### Rebuild notes

Tooling:

- ffmpeg/ffprobe: `/home/watcher/.hermes/tools/ffmpeg-9.0.1-linux-x64/bin/{ffmpeg,ffprobe}`
- edge-tts 7.4.2: `/home/watcher/.cache/dealpilot-media/venv/bin/edge-tts`

```bash
ASSETS=/home/watcher/work/DealPilotAI/docs/hackathon-mania/submissions/qday/assets
EDGE=/home/watcher/.cache/dealpilot-media/venv/bin/edge-tts
FFMPEG=/home/watcher/.hermes/tools/ffmpeg-9.0.1-linux-x64/bin/ffmpeg

# 1) Narration + VTT
"$EDGE" --voice en-US-AndrewNeural --rate=-5% \
  --file "$ASSETS/NARRATION.txt" \
  --write-media "$ASSETS/narration.mp3" \
  --write-subtitles "$ASSETS/narration.vtt"

# 2) WAV companion + aligned SRT (from VTT / build script)
"$FFMPEG" -y -i "$ASSETS/narration.mp3" -c:a pcm_s16le "$ASSETS/narration.wav"

# 3) Framed slides + Ken Burns silent video + burned captions
#    See /tmp/qday-demo-build/build_demo.py and demo-timeline.json
#    Then burn captions:
"$FFMPEG" -y -i /tmp/qday-demo-build/video_silent.mp4 -i "$ASSETS/narration.mp3" \
  -vf "subtitles=$ASSETS/narration-aligned.srt:force_style='FontName=DejaVu Sans,FontSize=20,PrimaryColour=&H00FFFFFF,OutlineColour=&H00151515,BorderStyle=3,Outline=1,Shadow=0,MarginV=36,Alignment=2'" \
  -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p \
  -c:a aac -b:a 192k -shortest -movflags +faststart \
  "$ASSETS/DealPilotAI-QDay-demo.mp4"
```

Framed 1920×1080 stills used by the slideshow live in `frames/`. Package
refresh copies final media into
`.local-evidence/qday-package-2026-12-10/` and rebuilds
`DealPilotAI-QDay-docs-media.zip`.

## Reusable authored assets

- `NARRATION.txt`: exact current-candidate voiceover, with honest local-evidence scope.
- `presentation.html`: self-contained 16:9 title/evidence cards; open locally and
  use Left/Right arrow keys. These are explanatory graphics, not app screenshots.
- `architecture.svg` / `architecture.png`: original diagram of implemented boundaries
  and pending Aevum activation. Retain the disclosure footer.
- `title.png`, `scope.png`: editorial cards rendered from the HTML deck.
- `narration-draft.srt`: editable estimated subtitles (superseded by aligned SRT for the video).
- `ELEVENLABS_HANDOFF.md`: optional ElevenLabs plugin path (blocked this session).
- `narration-generation.json`: actual TTS provenance (edge-tts for the shipped audio).
- `ASSET_MANIFEST.json`: SHA256/size inventory of prepared assets.
- `demo-timeline.json`: slide timing used for the silent render.

## Actual local browser captures

- `local-storefront.png`: real Flask/Jinja sample storefront; fixture stock and
  deterministic offline assistance only. Not hosted merchant inventory.
- `local-wallet-control.png`: real local QDay quote page before wallet proof;
  synthetic verified identity, catalog and EIP-1193 provider.
- `local-invoice-consent.png`: local PostgreSQL invoice preparation before consent.
- `local-unsigned-instructions.png`: persisted local consent releases instructions;
  no allowance/payment send is executed by this media capture.
- `local-merchant-orders.png`: current synthetic merchant's authorized order list;
  pending payment and fulfillment remain distinct.

Invoice captures use the existing regression fixture (SKU-1 / 2 tUSD8), not the
prepared DP-PLANT-008 / 1 tUSD8 terms. The distinction avoids fabricating an
executed sample invoice. Every capture carries a visible LOCAL TEST banner. Invoice fixture clocks are
fixed to 2023 for deterministic assertions; that displayed expiry is not a current
payable invoice. The fixture shell also retains its legacy PayPal demo banner;
it is not the accepted QDay activation profile.
`capture-provenance.json` records which captures actually exist. Do not claim
checklist entries as captured until their files and provenance are present.

## Final operator footage — not captured in this pass

- [ ] Reviewed deployment on Aevum: actual router address/create transaction.
- [ ] Accepted exact candidate showing DP-PLANT-008 and approved token terms.
- [ ] Actual buyer wallet consent, exact allowance and invoice payment.
- [ ] Receipt correlation/confirmations, repeated verification and restart recovery.
- [ ] Truthful merchant inspection; no invented shipping/delivery.
- [ ] Public video URL after publication approval (local MP4 exists; not a settled TestNet proof).

Use 1920×1080 for editorial cards and landscape app footage, with readable text.
For browser detail views retain enough height to avoid cropped controls. Avoid
rapid transitions, music over technical details and wallet secrets in frame.
