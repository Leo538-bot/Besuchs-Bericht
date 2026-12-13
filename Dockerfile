# Linux amd64, Python 3.13 slim Bookworm. Keine nachinstallierten Pakete.
FROM python:3.13-slim-bookworm@sha256:1284ed9f6807edb3fb05db99bce501971395b964ea445bc6d19d4eb5712ffeb6
LABEL org.opencontainers.image.title="Besuchsbericht" org.opencontainers.image.version="0.2.0"
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY app.py verbindungstest.py config.json felder.json ./
COPY bericht/ ./bericht/
COPY web/ ./web/
USER 10001:10001
CMD ["python", "app.py", "--no-browser"]
