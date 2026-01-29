# Frequently Asked Questions (FAQ)

## General Questions

### Q: How does the bot work?
**A:** Every day at 9:00 AM, the bot automatically collects news from 13 sources, filters them by relevance (keywords + freshness), and sends the top 5 news items to all subscribers.

### Q: How do I subscribe to the newsletter?
**A:** Find the bot in Telegram and send the command `/start`. After that, you will automatically receive a daily digest.

### Q: Can I receive news at any time?
**A:** Yes! Use the command `/now` to instantly receive up-to-date news.

### Q: Where does the news come from?
**A:** The bot collects news from 13 verified sources from Kazakhstan, Uzbekistan, Kyrgyzstan, and Tajikistan, specializing in startups and technology.

## Technical Questions

### Q: What technologies are used?
**A:**
- **Language**: Python 3.8+
- **Bot**: python-telegram-bot
- **Parsing**: BeautifulSoup4, feedparser
- **Scheduler**: APScheduler
- **HTTP**: aiohttp (asynchronous requests)

### Q: How does the bot determine the most important news?
**A:** A scoring system is used:
- **+10 points** for each keyword (investments, round, startup, etc.)
- **Up to +20 points** for freshness (the last 24 hours are valued higher)
- News items are sorted by final rating

### Q: How are duplicates avoided?
**A:** Each news URL is saved to a local database (JSON). When re-parsed, the URL is checked against the database.

### Q: What if a source is unavailable?
**A:** The bot will continue working with other sources. Errors are logged but do not interrupt the overall process.

### Q: Can I add my own sources?
**A:** Yes! Open the `startup_news_bot.py` file and add the new URL to the `self.sources` list in the `NewsAggregator` class.

## Problems and Solutions

### Q: The bot won't start
**A:** Check:
1. Are all dependencies installed: `pip install -r requirements.txt`
2. Is the bot token correct?
3. Is internet access available?
4. Check the logs for errors.

### Q: Not receiving notifications
**A:** Check:
1. Have you sent the `/start` command?
2. Is the bot running?
3. Is the scheduler time correct?
4. Are there any errors in the logs?

### Q: Strange news items are arriving
**A:** Adjust the keywords in the `filter_top_news()` method. Add relevant terms or remove irrelevant ones.

### Q: Too many/too few news items
**A:** Change the parameter in the `get_top_news(N)` call, where N is the desired number of news items.

### Q: News in the wrong language
**A:** Set up language filtering or select sources in the desired language.

## Setup and Customization

### Q: How do I change the sending time?
**A:** Open `startup_news_bot.py` and change the parameters in `CronTrigger`:
```python
CronTrigger(hour=9, minute=0, timezone='Asia/Almaty')
```

### Q: How do I add new keywords?
**A:** In the `filter_top_news` method, find the `priority_keywords` list and add your own words:
```python
priority_keywords = [
'investment', 'round', 'funded',
'your_word1', 'your_word2',
]
```

### Q: Is it possible to change the message format?
**A:** Yes! Modify the `format_news_message()` function. Use HTML tags:
- `<b>text</b>` - bold
- `<i>text</i>` - italic
- `<a href="url">text</a>` - link

### Q: How do I use environment variables?
**A:** Create a `.env` file similar to `.env.example` and fill in the values. The bot will load them automatically.

## Deployment

### Q: How do I run it in Docker?
**A:**
```bash
docker-compose up -d
```
Or:
```bash
docker build -t news-bot .
docker run -d news-bot
```

### Q: How do I run it on a server 24/7?
**A:** Use systemd or supervisor. Configuration examples are in `USAGE.md`.

### Q: Is a database required?
**A:** No, not for the basic version - JSON is used. For production, PostgreSQL is recommended.

### Q: How do I monitor the bot's operation?
**A:** See the logs:
- Locally: console output
- Docker: `docker logs news-bot`
- Systemd: `journalctl -u news-bot`

## Performance

### Q: How long does parsing take?
**A:** Typically 30-60 seconds for all sources (depending on internet speed and site load).

### Q: How much memory does the bot use?
**A:** About 50-100 MB of RAM in idle mode, up to 200 MB during active parsing.

### Q: Is it possible to speed up parsing?
**A:** Yes! Increase parallelism in aiohttp or use caching (Redis).

### Q: Is there a limit on the number of subscribers?
**A:** Telegram limits the number of messages to 30 per second. Throttling is required for a large number of users.

## Security

### Q: Is it safe to store the token in code?
**A:** No! Use environment variables or the .env file (don't commit it to Git).

### Q: How can I protect myself from spam?
**A:** Add user verification and rate limiting for the /now command.

### Q: Can the bot be blocked by sources?
**A:** Yes, if the requests are too frequent. Use reasonable intervals (no more than once per minute from a single source).

## Advanced Features

### Q: Is it possible to add a database?
**A:** Yes! Replace NewsStorage with a class that supports SQLite.

/PostgreSQL.

### Q: How can I add category filtering?
**A:** Add the `category` field to `NewsItem` and filtering logic to `filter_top_news()`.

### Q: Can I add news search?
**A:** Yes! Add the `/search <query>` command and a method to search through saved news.

### Q: How can I add multilingual support?
**A:** Use the `gettext` library or the built-in dictionary to translate the interface.

### Q: Can I add a web interface?
**A:** Yes! Use Flask/FastAPI to create a web control panel.

## Licensing and Distribution

### Q: Can I use this commercially?
**A:** Yes, the project is licensed under the MIT License - free to use.

### Q: Do I need to attribute the author?
**A:** MIT License is preferred, but not required.

### Q: Can I sell this bot?
**A:** Yes, but make sure you comply with the news source API terms of use.

## Support

### Q: Where can I get help?
**A:**
1. Check the logs
2. Read the documentation (README.md, USAGE.md, ARCHITECTURE.md)
3. Check the Issues on GitHub
4. Create a new issue describing the problem

### Q: How do I suggest an enhancement?
**A:** Create an issue on GitHub with the "enhancement" tag or submit a pull request.

### Q: How do I report a bug?
**A:** Create an Issue on GitHub with:
- Problem Description
- Steps to Reproduce
- Error Logs
- Python Version and Dependencies

## Best Practices

### Q: How often should I update dependencies?
**A:** Check for updates once a month: `pip list --outdated`

### Q: Do I need to make a backup?
**A:** Yes! Save the `processed_news.json` file regularly.

### Q: How do I test changes?
**A:** Use `test_parser.py` before running the main bot.

### Q: Should I use a virtual environment?
**A:** Absolutely! `python -m venv venv && source venv/bin/activate`

## Performance and Optimization

### Q: How can I reduce memory usage?
**A:**
1. Limit the number of articles processed
2. Clear old entries from `processed_news.json`
3. Use streaming for large files

### Q: How can I speed up my bot's startup?
**A:**
1. Use caching for RSS feeds
2. Increase the number of simultaneous HTTP requests
3. Use a CDN for static resources

---

**Didn't find the answer to your question?** Create an issue on GitHub!