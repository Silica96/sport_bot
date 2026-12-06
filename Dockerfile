FROM python:3.10-alpine
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /data
RUN apk add --no-cache tzdata && adduser -D bot
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY python/*.py ./
USER bot
HEALTHCHECK --interval=5s --timeout=3s --start-period=20s --retries=3 CMD test -f /tmp/sport-bot-ready
CMD ["python3", "telegram_bot.py"]
