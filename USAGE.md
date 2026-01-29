# Installation and Usage Guide

## Quick Start

### 1. Cloning the Repository
```bash
git clone <repository-url>
cd startup-news-bot
```

### 2. Installing Dependencies
```bash
pip install -r requirements.txt
```

### 3. Running the Bot
```bash
python startup_news_bot.py
```

## Using Docker

### Building the Image
```bash
docker build -t startup-news-bot .
```

### Starting a container
```bash
docker run -d --name news-bot startup-news-bot
```

### Using docker-compose
```bash
docker-compose up -d
```

## Testing the parser

Before launching the bot, we recommend testing the parser:

```bash
python test_parser.py
```

This script:
- Collects news from all sources
- Shows statistics for each source
- Displays the top 5 news items
- Shows a sample formatted message

## Working with the bot

### Telegram commands

1. **Start the bot and subscribe**
```
/start
```
After that, you will receive a daily newsletter at 9:00 AM.

2. **Getting the latest news**
```
/now
```
The bot will collect and send the top 5 news items right now.

## Setup

### Changing the sending time

Open `startup_news_bot.py` and find the line:

```python
scheduler.add_job(
send_daily_digest,
trigger=CronTrigger(hour=9, minute=0, timezone='Asia/Almaty'),
...
)
```

Change `hour` and `minute` to the desired values.

### Changing the number of news items in the digest

Find the calls to `get_top_news(5)` and change the number 5 to the desired number.

### Adding New Sources

In the `startup_news_bot.py` file, find the `self.sources` list in the `NewsAggregator` class and add a new source:

```python
self.sources = [
# ... existing sources
('https://new-source.com', 'NewSource Name'),
]
```

### Changing Filter Keyword(s)

In the `filter_top_news` method of the `NewsAggregator` class, find the `priority_keywords` list and add your own keywords:

```python
priority_keywords = [
'investment', 'round', 'funded',
# add your own keywords
'blockchain', 'AI', 'machine learning',
]
```

## Project Structure

```
startup-news-bot/
├── startup_news_bot.py # Main bot file
├── specialized_parsers.py # Specialized parsers
├── test_parser.py # Test script
├── requirements.txt # Python dependencies
├── Dockerfile # Docker configuration
├── docker-compose.yml # Docker Compose configuration
├── .gitignore # Ignored Git files
├── README.md # Main documentation
├── USAGE.md # This guide
└── processed_news.json # Database of processed news (automatically created)
```

## Monitoring and Debugging

### Viewing Logs

The bot outputs detailed logs in Console:

```
2024-01-29 09:00:00 - INFO - Parsing Forbes.kz...
2024-01-29 09:00:05 - INFO - 8 news items collected from Forbes.kz
```

### Viewing processed news

The `processed_news.json` file contains a list of all processed URLs:

```json
{
"processed_urls": [
"https://example.com/news/1",
"https://example.com/news/2"
]
}
```

### Clearing the processed news database

If you need to start over:

```bash
rm processed_news.json
```

## Troubleshooting

### The bot is not collecting news

1. Check that sources are available in the browser
2. Make sure User-Agent is not blocked
3. Check the logs for errors

### Not receiving notifications

1. Make sure you sent the '/start' command
2. Check the bot token is correct
3. Make sure the bot is running

### Duplicate news items

If duplicates appear:
1. Delete 'processed_news.json'
2. Restart the bot

### Incorrect formatting

If messages arrive without formatting:
- Make sure you use 'parse_mode='HTML'' in your code

## Performance

### Optimization

1. **Caching**: Add Redis to cache parsing results
2. **Parallelism**: Increase the number of concurrent requests
3. **Database**: Use PostgreSQL instead of JSON

### Limitations

- Maximum of 15 articles from each source per pass
- HTTP request timeout: 15 seconds
- Maximum description length: 300 characters

## Production Deployment

### Using systemd (Linux)

Create the file `/etc/systemd/system/news-bot.service`:

```ini
[Unit]
Description=Startup News Bot
After=network.target

[Service]
Type=simple
User=your-user
WorkingDirectory=/path/to/bot
ExecStart=/usr/bin/python3 /path/to/bot/startup_news_bot.py
Restart=always

[Install]
WantedBy=multi-user.target
```

Start:
```bash
sudo systemctl enable news-bot
sudo systemctl start news-bot
```

### Using supervisor

Create the file Configuration:

```ini
[program:news-bot]
command=/usr/bin/python3 /path/to/bot/startup_news_bot.py
directory=/path/to/bot
autostart=true
autorestart=true
stderr_logfile=/var/log/news-bot.err.log
stdout_logfile=/var/log/news-bot.out.log
```

## Security

### Recommendations

1. Don't store the token in plaintext in your code.
2. Use environment variables:
```python
import os
TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
```
3. Restrict access to the token file.
4. Update dependencies regularly.

## Support and Feedback

If you encounter problems:
1. Check the logs.
2. Ensure dependencies are up-to-date.
3. Check the availability of news sources.

## License

MIT License - free to use for commercial and non-commercial purposes.