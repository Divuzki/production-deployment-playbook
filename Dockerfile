FROM python:3.12-slim

# Run as a non-root user, no build tools in the final image.
RUN useradd --create-home app
WORKDIR /app
COPY service ./service
USER app

ENV HOST=0.0.0.0 PORT=8000 PYTHONUNBUFFERED=1
EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"

CMD ["python", "-m", "service.app"]
