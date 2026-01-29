#Startup News Aggregator

A Telegram bot for automatically monitoring, collecting, and distributing news about startups and technologies from leading sources in Central Asia.

## 🎯 Features

- **Automatic parsing** of 13 startup news sources
- **Smart filtering** - prioritization by keywords (investments, rounds, exits)
- **Deduplication** - elimination of duplicate news
- **Daily newsletter** - top 5 news every day at 9:00 AM
- **On-demand mode** - get current news with the /now command

## 📋 News sources

1. digitalbusiness.kz
2. er10.kz
3. the-tech.kz
4. spot.uz
5. limon.kg
6. bluescreen.kz
7. astanahub.com
8. it-park.uz
9. forbes.kz
10. kursiv.media
11. weproject.media
12. asiaplustj.info
13. profit.kz

## 🚀 Installation and Launch

### Requirements

- Python 3.8+
- pip

### Installing Dependencies

```bash
pip install -r requirements.txt
```

### Starting the Bot

```bash
python startup_news_bot.py
```

## 💬 Bot Commands

- `/start` - Start the bot and subscribe to the newsletter
- `/now` - Get the top 5 current news right now

## 🏗️ Architecture

### Modules

#### 1. NewsParser
Class for parsing news sites:
- Support for RSS feeds
- Parsing HTML pages using BeautifulSoup
- Extracting the title, URL, description, and publication date

#### 2. NewsStorage
Managing the database of processed news News:
- Storage in a JSON file
- Duplicate check by URL
- Automatic saving

#### 3. NewsAggregator
Main aggregation class:
- News collection from all sources
- Relevance filtering
- Prioritization by keywords and freshness

#### 4. Telegram Bot
- User command processing
- Daily automatic mailing (09:00 GMT+5)
- Message formatting with HTML markup

## 🔧 Technical implementation

### Parsing
A two-tier approach is used:
1. Attempt to parse the RSS feed (more structured data)
2. If RSS is not available, parse HTML using BeautifulSoup

### News filtering
Relevance scoring system based on:
- **Keywords** (+10 points for each match):
- Investments, round, funding, startup
- Technology, breakthrough, exit, IPO, venture
- **Freshness** (up to +20 points over the last 24 hours)

### Data Storage
- JSON file `processed_news.json` for tracking processed URLs
- Preventing duplicates during repeated runs

### Scheduler
- APScheduler for daily mailing
- Cron trigger: every day at 09:00 (Asia/Almaty)

## 📊 Message Format

Each news item contains:
- 📰 Headline
- 📍 Source
- 📝 Short description (up to 200 characters)
- 🔗 Link to full version
- ⏰ Date and time of publication

## 🛡️ Error Handling

- Logging of all operations
- Graceful degradation when sources are unavailable
- Timeouts for HTTP requests (15 seconds)
- Handling invalid RSS feeds

## 📝 Logging

Full logging:
- Start/stop parsing of each source
- Number of collected news items
- Parsing errors
- Sending messages to users

## 🔐 Security

- User-Agent in HTTP requests
- HTML sanitization in descriptions
- Text length limit
- Injection protection via parse_mode='HTML'

## 🚧 Potential improvements

1. **Database**: Migrate from JSON to SQLite/PostgreSQL
2. **Caching**: Redis for caching parsing results
3. **ML filtering**: Using NLP for better relevance
4. **Personalization**: Customizing topics for each user
5. **Analytics**: Statistics on popular sources and topics
6. **Webhook**: Transition from polling to webhook for production
7. **Multilingual**: Translation of news into Russian/English

## 📄 License

MIT License

## 👨‍💻 Author

Developed for a test assignment

## 🐛 Known limitations

- Some websites may block parsing
- RSS feeds may be outdated or missing
- HTML parsing depends on the website structure (may break during redesign)

## 📞 Support

If problems arise:
1. Check the logs
2. Ensure the sources are accessible
3. Check the Telegram bot token
