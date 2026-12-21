FROM python:3.12-slim
WORKDIR /app
COPY . .
ENV PRTC_POLL_SECONDS=3600
EXPOSE 8080
CMD ["sh", "-c", "python3 poller.py & exec python3 api.py"]
