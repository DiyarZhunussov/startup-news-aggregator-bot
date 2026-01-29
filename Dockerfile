FROM python:3.11-slim

WORKDIR /app

# Installing dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copying the code
COPY startup_news_bot.py .

# Creating a directory for data
RUN mkdir -p /data
VOLUME /data

# Launching the bot
CMD ["python", "startup_news_bot.py"]