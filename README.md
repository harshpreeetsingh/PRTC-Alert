# PRTC Alert

A simple app for Punjab commuters. It watches PRTC, PUNBUS and Punjab Roadways protest and strike updates, checks them across sources, and tells you if your route may be affected before you leave.

## How it works

Users save routes and depots. The backend collects public updates from official transport notices, union posts, local news, verified journalist accounts and user reports. It extracts the event, date, depot, route area and service impact, then groups duplicate reports into one incident.

Every incident gets a status such as **rumour**, **planned protest**, **likely disruption**, **confirmed shutdown** or **resolved**. Notifications only go out when the incident is relevant to a saved route and passes a confidence check. Each alert shows when it was last verified and links to the original sources.

This folder is a complete cross-platform web/PWA MVP. Run `python3 api.py`, open `http://localhost:8080`, and install it from the browser on Android or iOS. The production app can use the same interface as a native Android and iOS shell.

## Run the MVP

```bash
cd prtc-protest-notifier
python3 api.py
```

The API exposes `/api/health` and `/api/incidents?district=Patiala`. `sources.json` is the source registry. The included incidents are clearly marked demo data so a prototype cannot accidentally present them as live travel advice.

To poll public news feeds every hour, run `python3 poller.py`. It writes `incidents.json` with the original article URL, publisher, publication time, matched district and a source-first “reported” status. Set `PRTC_POLL_SECONDS=1800` for a 30-minute interval. The poller keeps uncertainty visible and never upgrades a single article to “confirmed”.

## Deploy continuously

The included `Dockerfile` runs the poller and API together. `render.yaml` is ready for a Render deployment. The service needs persistent storage for `incidents.json` in production, or that file should be moved to a database before multiple instances are used.

## Alert pipeline

The next worker reads RSS, official notices and approved public feeds into the incident schema. It deduplicates by date, district, union, protest type and route impact. A notice is promoted from `planned` to `confirmed` only after an official source or two independent reports agree. Every alert expires at its end time and is rechecked before notification delivery.

## Deep product notes

- Never turn one social post into a confirmed strike.
- Keep the original Punjabi text and an English/Punjabi summary.
- Expire alerts automatically after their end time, then ask for a fresh check.
- Let users report what they see at a depot, with abuse controls and a trust score.
- Separate a protest at a depot from a statewide chakka jam.
- Show alternatives such as private buses, trains or nearby depots when confidence is high.

The app informs people about travel disruption. It does not represent PRTC or any union.
