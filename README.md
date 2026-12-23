# PRTC Alert

A simple app for Punjab commuters. It lists news reports about PRTC, PUNBUS and Punjab Roadways disruptions.

## How it works

The poller reads Google News RSS searches. The app shows the latest successful snapshot and source links, with a warning after two hours. A static preview has no feed. Saved routes stay in this browser. Native push, automatic verification and route-specific delivery are not implemented. Run `python3 test_alert.py` for the offline checks.

## Run the MVP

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
