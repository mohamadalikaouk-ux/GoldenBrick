FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 HOST=0.0.0.0 PORT=8000 TRUST_PROXY=1 MAX_DAILY_USD=3 OBSIDIAN_VAULT=/app/Koukss
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN useradd -m app && chown -R app /app
USER app
EXPOSE 8000
# ANTHROPIC_API_KEY is injected by the host as a secret environment variable; it is never baked into the image.
# Start command is part of the image: leave Render's "Docker Command" empty.
CMD ["python", "server.py"]
