FROM python:3.12-slim
WORKDIR /app
RUN useradd -m runner && chown runner /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY alerts.py push.py api.py poller.py index.html app.js sw.js styles.css icon.svg manifest.webmanifest ./
USER runner
ENV PRTC_POLL_SECONDS=3600 BIND_HOST=0.0.0.0 PYTHONUNBUFFERED=1
EXPOSE 8080
CMD ["sh", "-c", "python3 poller.py & exec python3 api.py"]
