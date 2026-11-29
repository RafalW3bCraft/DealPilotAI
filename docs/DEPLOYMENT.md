# Deployment and rollback

The existing service is `dealpilotai-staging` in `us-central1`, reached through
Firebase Hosting at `https://ifdeal.tech`. It is a billed staging environment;
the approved one-instance setting is not a hard spending cap.

Firebase configuration lives in `deployment/firebase/`. Its public directory is
resolved relative to that configuration file. Use explicit project/config paths:

```bash
firebase deploy --only hosting --project dealpilotai-hackathon-261126 \
  --config deployment/firebase/firebase.json
```

The Hosting rewrite routes dynamic requests to the existing Cloud Run service.
Cloud Run application images are built separately. Build only committed,
allowlisted runtime source; never upload `.env`, local databases, the supplied
chat ZIP, private backups, or user attachments. Pin the deployed image digest.

Deploy a no-traffic candidate first. Verify health, HTTPS, shared-session
persistence, account behavior, catalog provenance, real AI and the enabled
user journeys before assigning traffic. Keep the previous verified revision as
the rollback target. Record the source commit, image digest and revision in
`docs/hackathon-mania/FIREBASE_STAGING.md`.

Before enabling the new platform, follow the schema and account gates in
[the platform guide](PLATFORM_GUIDE.md). Explicit public-account activation is
separate from deploying the image. Do not use the local demo profile as a hosted
configuration. Limited shopper/platform accounts, merchant applications, community
and support are now activated; payments and affiliate fetching remain off. See the
[current release record](hackathon-mania/RELEASE_CANDIDATE.md) for the actual source,
image, revision, rollback target and remaining production gates.

Release checks include compilation, Ruff, dependency consistency and audit,
working-source secret review, unit/integration/browser tests, a disposable
PostgreSQL run, exact-candidate CI, and an independent authorization review.
Rollback must preserve any new account, community and support records; do not
drop tables to make an older binary start.
