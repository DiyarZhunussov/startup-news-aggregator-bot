# Project architecture

## Component Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        TELEGRAM BOT                              │
│                                                                   │
│  ┌──────────────┐         ┌──────────────┐                      │
│  │  /start      │         │    /now      │                      │
│  │  Command     │         │  Command     │                      │
│  └──────┬───────┘         └──────┬───────┘                      │
│         │                        │                               │
│         └────────────┬───────────┘                               │
└──────────────────────┼───────────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────────┐
│                    NEWS AGGREGATOR                               │
│                                                                   │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │              collect_news()                                 │ │
│  │  ┌──────────────────────────────────────────────────────┐  │ │
│  │  │         NEWS PARSER                                   │  │ │
│  │  │                                                        │  │ │
│  │  │  ┌──────────────┐    ┌──────────────┐               │  │ │
│  │  │  │ RSS Parser   │    │ HTML Parser  │               │  │ │
│  │  │  └──────┬───────┘    └──────┬───────┘               │  │ │
│  │  │         │                    │                        │  │ │
│  │  │         └────────┬───────────┘                        │  │ │
│  │  └──────────────────┼────────────────────────────────────┘  │ │
│  └────────────────────┼────────────────────────────────────────┘ │
│                       │                                           │
│                       ▼                                           │
│  ┌─────────────────────────────────────────────────────────────┐│
│  │              filter_top_news()                              ││
│  │                                                              ││
│  │  • Keyword scoring (+10 per match)                          ││
│  │  • Freshness scoring (up to +20)                            ││
│  │  • Sort by priority                                         ││
│  │  • Return top N                                             ││
│  └─────────────────────────────────────────────────────────────┘│
└──────────────────────────┬────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                      NEWS STORAGE                                │
│                                                                   │
│  ┌─────────────────────────────────────────────────────────────┐│
│  │  processed_news.json                                        ││
│  │                                                              ││
│  │  {                                                           ││
│  │    "processed_urls": [                                      ││
│  │      "https://example.com/news/1",                          ││
│  │      "https://example.com/news/2",                          ││
│  │      ...                                                     ││
│  │    ]                                                         ││
│  │  }                                                           ││
│  └─────────────────────────────────────────────────────────────┘│
│                                                                   │
│  • Deduplication check                                           │
│  • Persistent storage                                            │
│  • Auto-save on update                                           │
└───────────────────────────────────────────────────────────────────┘


┌─────────────────────────────────────────────────────────────────┐
│                        SCHEDULER                                 │
│                                                                   │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │  APScheduler                                                │ │
│  │                                                              │ │
│  │  CronTrigger(hour=9, minute=0, timezone='Asia/Almaty')     │ │
│  │                                                              │ │
│  │  ┌──────────────────────────────────────────────────────┐  │ │
│  │  │  send_daily_digest()                                  │  │ │
│  │  │                                                        │  │ │
│  │  │  1. Collect news from all sources                     │  │ │
│  │  │  2. Filter top 5 news                                 │  │ │
│  │  │  3. Format message                                    │  │ │
│  │  │  4. Send to all subscribers                           │  │ │
│  │  └──────────────────────────────────────────────────────┘  │ │
│  └────────────────────────────────────────────────────────────┘ │
└───────────────────────────────────────────────────────────────────┘
```

## Data flow

### 1. News gathering

```
Sources → HTTP Request → HTML/RSS → BeautifulSoup/feedparser → NewsItem objects
```

### 2. Processing

```
NewsItem[] → Deduplication → Keyword Scoring → Freshness Scoring → Sorted List
```

### 3. Delivery

```
Top NewsItems → Format HTML → Telegram API → User
```

## Classes and their responsibilities

### NewsItem
- **Purpose**: Presentation of one news
- **Fields**: title, url, description, pub_date, source
- **Methods**: to_dict(), from_dict()

### NewsStorage
- **Purpose**: Управление обработанными новостями
- **Storage**: JSON file
- **Methods**: 
  - is_processed(url) - Checking for duplicates
  - add_processed(url) - Adding a URL
  - load() / save() - Working with a file

### NewsParser
- **Purpose**: Parsing news websites
- **Methods**:
  - fetch_page(url) - Getting HTML
  - parse_rss_feed() - RSS parsing
  - parse_generic_site() - HTML parsing

### NewsAggregator
- **Purpose**: Orchestration of collection and filtering
- **Methods**:
  - collect_news() - Collection from all sources
  - filter_top_news() - Selection of top
  - get_top_news() - Full cycle

## Filtering algorithm

```python
for each news_item:
    score = 0
    
    # Keyword scoring
    for keyword in priority_keywords:
        if keyword in (title + description).lower():
            score += 10
    
    # Freshness scoring
    hours_old = (now - pub_date).hours
    if hours_old < 24:
        score += (20 - hours_old)
    
    news_item.priority_score = score

sorted_news = sort(news_items, key=priority_score, reverse=True)
return sorted_news[:N]
```

## Keywords for prioritization

### Russian
- инвестиц
- раунд
- финансирован
- стартап
- запуск
- технолог
- прорыв
- экзит
- IPO
- венчур
- фонд

### English
- investment
- funding
- startup
- launch
- round
- million
- billion
- acquired
- acquisition

## Data sources

| Source | Parsing Method | Priority |
|----------|---------------|-----------|
| digitalbusiness.kz | RSS/HTML | Medium |
| er10.kz | RSS/HTML | Medium |
| the-tech.kz | RSS/HTML | High |
| spot.uz | RSS/HTML | Medium |
| limon.kg | RSS/HTML | Medium |
| bluescreen.kz | RSS/HTML | Medium |
| astanahub.com | HTML | High |
| it-park.uz | RSS/HTML | High |
| forbes.kz | HTML | High |
| kursiv.media | HTML | High |
| weproject.media | RSS | High |
| asiaplustj.info | RSS/HTML | Low |
| profit.kz | RSS/HTML | Medium |

## Error Handling

### Parsing level
- Timeout (60 seconds)
- HTTP errors (404, 500, etc.)
- Malformed HTML/RSS
- Missing required fields

**Strategy**: Logging + source skipping

### Bot level
- Telegram API errors
- Rate limiting
- Network issues

**Strategy**: Retry с exponential backoff

### Storage level
- File I/O errors
- JSON parsing errors
- Disk full

**Strategy**: Logging + continuing with empty storage

## Scaling

### Horizontal
- Multiple bot instances
- Source distribution
- Shared storage (Redis/PostgreSQL)

### Vertical
- Increase in HTTP workers
- Parallel parsing
- Batch processing

## Monitoring

### Metrics
- Number of collected news items
- Parsing time for each source
- Number of errors
- Number of subscribers
- Message delivery success rate

### Logging
- INFO: Collection/filtering operations
- WARNING: Unavailable sources
- ERROR: Critical errors