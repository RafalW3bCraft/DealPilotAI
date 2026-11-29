# Short demo and narration

Use the supplied actual browser recording, or record the following on the local
profile. Do not open private credentials, admin tokens or request headers on video.

1. Explain the question: can clear budget information help shoppers reach quote
   review? Show the synthetic-evaluation label and authoritative catalog.
2. Ask for a desk lamp with30USD. Show the real assigned variant and recommendation
   source. This run uses deterministic ranking, not a model-inference claim.
3. For treatment show the server-authored budget/basket/remainder; compare the
   genuine control screenshot. Both variants retain the same purchase authority.
4. Select the recommendation and create a real quote. Show its server-verified
   price and that payment is unavailable; no payment is necessary for this metric.
5. Show RESULTS.html and actual Flagsmith exports. Explain exposed identities,
   quote conversions and the synthetic, predeclared scenario policy. An
   inconclusive result is valid; no human preference or business lift is inferred.
6. Point to SDK code, durable event checks, tests, reproduction and prior-work
   disclosure. Finish with known production and submission gates.

See the final evidence manifest for recording path, checksum, duration and scope.
The file is not automatically uploaded or publicly published.


## Delivered recording

DEMO.mp4 is a 126.96-second edit of actual application/browser
captures and the actual Flagsmith dashboard screenshot. It shows the problem,
hypothesis, control, treatment, quote review, flag/allocation/results and limits.
Captions identify still captures and synthetic traffic. The original228.92-second
walkthrough remains private; the earlier 56.96-second excerpt is retained as
[evidence/walkthrough.webm](evidence/walkthrough.webm).

No extra exposures or conversions were generated during editing. A browser
playback edit timed out after 70 seconds; that private partial recording is retained
and no completion was claimed for it. The final MP4 was assembled with a pinned,
isolated imageio-ffmpeg 0.8.1 editing tool; this adds no application dependency.
That original edit has no voiceover. Actual results and reproduction are in this package.

## Narrated final presentation

Use [DEMO_NARRATED.mp4](DEMO_NARRATED.mp4) as the preferred presentation. It adds
an English ElevenLabs voiceover, twelve coherent widescreen chapters, actual
application/provider captures and synchronized captions. The earlier silent
DEMO.mp4 and source evidence are preserved. [NARRATION.md](NARRATION.md) contains
the exact spoken script; [DEMO_NARRATED.srt](DEMO_NARRATED.srt) is the caption file.
Synthetic traffic, deterministic ranking, inconclusive human impact and the
absence of payments are disclosed in the narration. Editing creates no new
experiment events and changes no application or provider state. See
[narrated provenance](evidence/narrated-video-provenance.json) for verification.
