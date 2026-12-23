# PRTC Alert

A simple app for Punjab commuters. It lists news reports about PRTC, PUNBUS and Punjab Roadways disruptions.

## How it works

The poller reads Google News RSS searches. The app shows the latest successful snapshot and source links, with a warning after two hours. A static preview has no feed. Saved routes stay in this browser. Alerts cover all Punjab. Route-specific delivery and automatic verification are not implemented. Run `python3 test_alert.py` for the offline checks.

## Phone alerts

For personal alerts on Android or iOS, install [ntfy](https://ntfy.sh/), subscribe to the same high-entropy topic as the repository secret NTFY_TOPIC on ntfy.sh, and allow notifications. The topic acts like a password. Anyone with it can publish or read messages. Only public news belongs here. The service can temporarily cache messages for offline delivery. Unsubscribe in ntfy to stop.

For your own fork, generate a random topic with `python3 -c "import secrets; print(secrets.token_hex(24))"` and set that Actions secret. Enable the Punjab bus alerts workflow and run it once to establish a baseline. It checks twice an hour, subject to Actions delays and availability. It sends one digest per batch of new matching headlines from the last 12 hours. Deduplication uses article IDs in the Actions cache. Cache eviction resets the baseline. Check the workflow after extended repository inactivity.

## Installed web app alerts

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
