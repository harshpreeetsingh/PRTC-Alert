# PRTC Alert

[Live demo](https://prtc-alerts.kindly-snowboard.workers.dev/)

A simple app for Punjab commuters. It lists news reports about PRTC, PUNBUS and Punjab Roadways disruptions.

![Example showing how to check delivery on this device](.github/demo.svg)

On iPhone, launch the site from your Home Screen first. Enable alerts, then reopen **Alerts** and choose **Send test**. If nothing appears, check browser permission and system notification settings before retrying after one minute. A test confirms delivery only. Check travel reports with your depot.

[Project banner](.github/banner.png) · [Portfolio](https://harshpreeetsingh.github.io/Fieldwork/portfolio.html)

## How it works

The poller reads Google News RSS searches. The app shows the latest successful snapshot and source links, with a warning after two hours. A static preview has no feed. Saved routes stay in this browser. Alerts cover all Punjab. Route-specific delivery and automatic verification are not implemented. Run `python3 test_alert.py` for the offline checks.

## Phone alerts without a separate app

Open the hosted site and tap **Alerts → Enable**. Accept notifications on this device. On iOS 16.4+ open Safari, choose Share → Add to Home Screen, and launch that icon first. On Android, use Chrome. The server sends a welcome push before storing a subscription. Reopen Alerts and tap **Send test** to check delivery. The app confirms receipt after the browser accepts the notification for display. Each subscription can send one test per minute. Use Alerts → Turn off to remove it.

The GitHub workflow checks every half hour subject to scheduling delays. The Worker checks the public-feed branch every five minutes for the latest report snapshot. A Durable Object keeps the last feed, a VAPID key, and subscriptions. No account, phone number or saved route is required. The pilot supports 35 subscriptions. Notifications cover new matching headlines published in the last 12 hours after opt-in. Verify reports with your depot.

## Cloudflare setup

In edge run `npm ci`, `node test.mjs`, `sh test-worker.sh` (with Wrangler on PATH), `sh prepare.sh`, then `npx wrangler deploy`. If forking, change the public-feed repository URL in worker.js. Allow the workflow to write the public-feed branch. Run Punjab bus alerts once to populate the feed. Keep the same hostname and Durable Object when updating. New origins require new consent. Do not publish subscription endpoints or credentials.

## Alternative self-hosted Python setup

Use Python 3.12 and a single HTTPS origin. Install dependencies and generate the server key once on persistent storage shared by both processes.

```bash
python3 -m pip install -r requirements.txt
export PUSH_DIR="$HOME/.prtc-push"
export PUSH_ORIGIN="https://your-domain.example"
python3 push.py
python3 poller.py &
python3 api.py
```

Serve the API and site at the origin root behind HTTPS. In Docker mount a writable persistent directory for UID 1000, set both variables, and initialize the key there before startup. Leave PUSH_ORIGIN unset on ephemeral hosts. Keep the directory private. It contains the VAPID key and device endpoints. Back it up securely. Losing it requires subscribers to opt in again.

Tap the bell to enable or disable Web Push. On iPhone or iPad 16.4+, add the site to the Home Screen and launch it there first. New matching reports published after opt-in trigger notifications. Expired endpoints are removed on 404 or 410. For a small private deployment only, capped at 500 subscriptions. A static preview cannot register subscriptions.

Run `python3 -m unittest test_alert test_push` with dependencies installed. Delivery tests mock outbound services.

## Run locally

```bash
cd PRTC-Alert
python3 api.py
```

The API exposes `/api/health` and `/api/incidents?district=Patiala`. `sources.json` is the source registry. The incidents API returns 503 until the first successful poll.

To poll public news feeds every hour, run `python3 poller.py`. It writes `incidents.json` with the original article URL, publisher, publication time, matched district and a source-first “reported” status. Set `PRTC_POLL_SECONDS=1800` for a 30-minute interval. The poller keeps uncertainty visible and never upgrades a single article to “confirmed”.

## Deploy continuously

The included `Dockerfile` runs the poller and API together. `render.yaml` is ready for a Render deployment. The service needs persistent storage for `incidents.json` in production, or that file should be moved to a database before multiple instances are used.

## Planned alert pipeline

The next worker reads RSS, official notices and approved public feeds into the incident schema. It deduplicates by date, district, union, protest type and route impact. A notice is promoted from `planned` to `confirmed` only after an official source or two independent reports agree. Every alert expires at its end time and is rechecked before notification delivery.

## Deep product notes

- Never turn one social post into a confirmed strike.
- Keep the original Punjabi text and an English/Punjabi summary.
- Expire alerts automatically after their end time, then ask for a fresh check.
- Let users report what they see at a depot, with abuse controls and a trust score.
- Separate a protest at a depot from a statewide chakka jam.
- Show alternatives such as private buses, trains or nearby depots when confidence is high.

The app informs people about travel disruption. It does not represent PRTC or any union.

## Community

[Join the Discord](https://discord.gg/yzRuSd8bgT) for setup help, troubleshooting and ideas. Mention **PRTC-Alert** in **#app-support**. Use GitHub Issues for reproducible bugs and report security concerns privately.
