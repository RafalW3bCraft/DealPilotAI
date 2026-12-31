# DoraHacks entry draft

The 9 December event form starts with **Select a Build**, **Create new Build**, and **Select a track**. Select an existing DealPilotAI Build if it already represents this entry. Otherwise create a Build and keep its project page URL for the X post. DoraHacks supports creating a project listing separately from entering a hackathon. [DoraHacks Build guide](https://hellodorahacks.github.io/dorahacks-wiki/features/build/)

Upload the prepared video and use a link that works in a signed-out browser. For YouTube, **Unlisted** lets judges with the link watch without signing in. Suggested video title is **DealPilotAI | Build with CMC Round 2**. [Upload assets](ASSETS.md) · [YouTube visibility](https://support.google.com/youtube/answer/157177)

| Field | Value |
| --- | --- |
| Project name | DealPilotAI |
| Track | AI Agents and Automation |
| One-liner | A shopping assistant that uses CoinMarketCap references to shortlist merchant catalog items for a crypto-denominated budget. |
| Team | [DoraHacks entrant and team members] |
| Public repository | [Approved public candidate URL, pinned to the submission commit] |
| Working demo or video | [Public demo video URL after uploading the prepared `assets/DEMO.mp4`] |
| Organizer question | [Published X post permalink, such as `https://x.com/<username>/status/<id>`] |
| Endpoints | `GET https://pro-api.coinmarketcap.com/v3/cryptocurrency/quotes/latest` with `id=1&convert=USD` for the BTC demo. |

After the Build gets its own URL, complete the [X draft](SOCIAL_DRAFT.md) with that URL and the uploaded video URL. Return to the event, select **DealPilotAI** and **AI Agents and Automation**, and paste the published post permalink into the organizer answer. Set **Looking for teammates** according to your team preference. Review the agreements yourself and retain the confirmation when you submit. The official cutoff is 6:59 p.m. EST on 9 December. [Official rules](https://coinmarketcap.com/api/resources/api-hackathon-2026-11/) · [Operator checklist](SUBMISSION_CHECKLIST.md)

## Project description

Shoppers can describe what they need and set a budget in BTC, ETH, SOL, or BCH. DealPilotAI uses a current CoinMarketCap USD reference to shortlist individual USD catalog items, then shares the attributable reference and the screened catalog with the shopping model. Server-side grounding applies current merchant prices and availability and computes any proposed cart value from merchant prices. If reference data is unavailable, the advisor offers catalog-only suggestions and explains that the asset budget was skipped.

## Evidence and originality

On 9 December a real authenticated BTC/USD request returned HTTP 200. The browser advisor reused the cached quote and a real Featherless completion returned recommendations. The grounded results included a USD 18.50 organizer and a USD 12.99 cable management kit, for a USD 31.49 proposed cart. The narrated demo replays that verified result. The original CMC client is in pre-round commit `5038843` on 16 November. New work is the shopping-budget filter, model data handoff, merchant grounding checks, graceful degradation, and submission evidence. [Evidence](LIVE_EVIDENCE.md) · [Timeline](NEW_WORK.md)

## API feedback

Stable asset IDs, exact prices and quote timestamps made it possible to set a search ceiling and show provenance. Handling both string and integer `status.error_code`, several kinds of HTTP 429, and a wide quote payload added adapter work. A documented quote-only response and clear reset hints would simplify bounded agent clients. [Detailed feedback](LIVE_EVIDENCE.md#api-feedback)
