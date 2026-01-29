import asyncio
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Set
import json
from pathlib import Path

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from telegram.request import HTTPXRequest
from telegram.error import TimedOut
import aiohttp
from bs4 import BeautifulSoup
import feedparser
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

# For Fake HTTP Server
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
import os

# Fake HTTP server for Render (keeps Web Service alive)
class RenderPingHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")

def run_http_server():
    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(("0.0.0.0", port), RenderPingHandler)
    server.serve_forever()

# Start HTTP server in background thread
threading.Thread(target=run_http_server, daemon=True).start()


# Logging settings
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Bot token
TOKEN = "YOUR_TOKEN"

# File for storing processed news
# The file will be in the same folder as startup_news_bot.py.
STORAGE_FILE = Path("processed_news.json")


class NewsItem:
    """Class for presenting news"""
    def __init__(self, title: str, url: str, description: str, pub_date: datetime, source: str):
        self.title = title
        self.url = url
        self.description = description
        self.pub_date = pub_date
        self.source = source
    
    def to_dict(self) -> Dict:
        return {
            'title': self.title,
            'url': self.url,
            'description': self.description,
            'pub_date': self.pub_date.isoformat(),
            'source': self.source
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'NewsItem':
        return cls(
            title=data['title'],
            url=data['url'],
            description=data['description'],
            pub_date=datetime.fromisoformat(data['pub_date']),
            source=data['source']
        )


class NewsStorage:
    """Class for storing and managing processed news"""
    def __init__(self, storage_file: Path):
        self.storage_file = storage_file
        self.processed_urls: Set[str] = set()
        self.load()
    
    def load(self):
        """Loading processed URLs from a file"""
        if self.storage_file.exists():
            try:
                with open(self.storage_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.processed_urls = set(data.get('processed_urls', []))
                logger.info(f"Uploaded {len(self.processed_urls)} processed URLs")
            except Exception as e:
                logger.error(f"Error loading repository: {e}")
                self.processed_urls = set()
    
    def save(self):
        """Saving processed URLs to a file"""
        try:
            with open(self.storage_file, 'w', encoding='utf-8') as f:
                json.dump({'processed_urls': list(self.processed_urls)}, f, ensure_ascii=False, indent=2)
            logger.info(f"Saved {len(self.processed_urls)} processed URL")
        except Exception as e:
            logger.error(f"Error saving repository: {e}")
    
    def is_processed(self, url: str) -> bool:
        """Checking if the news has already been processed"""
        return url in self.processed_urls
    
    def add_processed(self, url: str):
        """Adding a URL to the list of processed ones"""
        self.processed_urls.add(url)
        self.save()
    
    def cleanup_old(self, days: int = 30):
        """Cleaning up old records (optional, for optimization)"""
        # You can add logic to remove old URLs
        pass


class NewsParser:
    """News parser base class"""
    def __init__(self, storage: NewsStorage):
        self.storage = storage
        self.session = None
    
    async def init_session(self):
        """Initializing an HTTP session"""
        if self.session is None:
            self.session = aiohttp.ClientSession(
                headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
            )
    
    async def close_session(self):
        """Closing an HTTP session"""
        if self.session:
            await self.session.close()
            self.session = None
    
    async def fetch_page(self, url: str) -> str:
        """Getting an HTML page"""
        await self.init_session()
        try:
            async with self.session.get(url, timeout=60) as response:
                if response.status == 200:
                    return await response.text()
                logger.warning(f"Status {response.status} for {url}")
        except Exception as e:
            logger.error(f"Error loading {url}: {e}")
        return ""
    
    async def parse_generic_site(self, url: str, source_name: str) -> List[NewsItem]:
        """A general parser for websites with a standard structure"""
        news_items = []
        html = await self.fetch_page(url)
        if not html:
            return news_items
        
        soup = BeautifulSoup(html, 'html.parser')
        
        # Search articles using various selectors
        article_selectors = [
            'article',
            '.post',
            '.news-item',
            '.article',
            '[class*="article"]',
            '[class*="post"]',
            '[class*="news"]'
        ]
        
        articles = []
        for selector in article_selectors:
            articles = soup.select(selector)
            if articles:
                break
        
        for article in articles[:15]:  # Limiting the amount to be processed
            try:
                # Search for a title
                title_elem = article.find(['h1', 'h2', 'h3', 'h4'])
                if not title_elem:
                    continue
                
                title = title_elem.get_text(strip=True)
                
                # Search for a link
                link_elem = article.find('a', href=True)
                if not link_elem:
                    link_elem = title_elem.find_parent('a', href=True)
                if not link_elem:
                    continue
                
                article_url = link_elem['href']
                if not article_url.startswith('http'):
                    from urllib.parse import urljoin
                    article_url = urljoin(url, article_url)
                
                # Checking for duplicates
                if self.storage.is_processed(article_url):
                    continue
                
                # Search for description
                desc_elem = article.find(['p', '.excerpt', '.description', '[class*="excerpt"]'])
                description = desc_elem.get_text(strip=True) if desc_elem else title
                
                # Publication date (default - current)
                pub_date = datetime.now()
                date_elem = article.find(['time', '.date', '[class*="date"]'])
                if date_elem:
                    try:
                        date_str = date_elem.get('datetime', date_elem.get_text(strip=True))
                        # Simple date handling (can be improved)
                        pub_date = datetime.now()
                    except:
                        pass
                
                news_item = NewsItem(
                    title=title,
                    url=article_url,
                    description=description[:300],  # Ограничиваем длину
                    pub_date=pub_date,
                    source=source_name
                )
                news_items.append(news_item)
                
            except Exception as e:
                logger.error(f"Error parsing article with {source_name}: {e}")
                continue
        
        return news_items
    
    async def parse_rss_feed(self, feed_url: str, source_name: str) -> List[NewsItem]:
        """RSS feed parsing"""
        news_items = []
        try:
            html = await self.fetch_page(feed_url)
            feed = feedparser.parse(html)
            
            for entry in feed.entries[:15]:
                try:
                    url = entry.get('link', '')
                    if self.storage.is_processed(url):
                        continue
                    
                    title = entry.get('title', '')
                    description = entry.get('summary', entry.get('description', ''))
                    
                    # Removing HTML tags from the description
                    soup = BeautifulSoup(description, 'html.parser')
                    description = soup.get_text(strip=True)[:300]
                    
                    # Date parsing
                    pub_date = datetime.now()
                    if hasattr(entry, 'published_parsed') and entry.published_parsed:
                        from time import mktime
                        pub_date = datetime.fromtimestamp(mktime(entry.published_parsed))
                    
                    news_item = NewsItem(
                        title=title,
                        url=url,
                        description=description,
                        pub_date=pub_date,
                        source=source_name
                    )
                    news_items.append(news_item)
                except Exception as e:
                    logger.error(f"Error parsing RSS element: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"Error parsing RSS {feed_url}: {e}")
        
        return news_items


class NewsAggregator:
    """Main class for news aggregation"""
    def __init__(self):
        self.storage = NewsStorage(STORAGE_FILE)
        self.parser = NewsParser(self.storage)
        
        # List of sources
        self.sources = [
            ('https://digitalbusiness.kz', 'DigitalBusiness.kz'),
            ('https://er10.kz', 'ER10.kz'),
            ('https://the-tech.kz', 'The-Tech.kz'),
            ('https://www.spot.uz', 'Spot.uz'),
            ('https://limon.kg', 'Limon.kg'),
            ('https://bluescreen.kz', 'BlueScreen.kz'),
            ('https://astanahub.com', 'AstanaHub'),
            ('https://it-park.uz', 'IT-Park.uz'),
            ('https://forbes.kz', 'Forbes.kz'),
            ('https://kursiv.media', 'Kursiv.media'),
            ('https://weproject.media', 'WeProject.media'),
            ('https://asiaplustj.info', 'AsiaPlus'),
            ('https://profit.kz', 'Profit.kz'),
        ]
    
    async def collect_news(self) -> List[NewsItem]:
        """Collecting news from all sources"""
        all_news = []
        
        for url, source_name in self.sources:
            logger.info(f"Парсинг {source_name}...")
            try:
                # Let's try RSS
                rss_urls = [
                    f"{url}/feed",
                    f"{url}/rss",
                    f"{url}/feed/",
                    f"{url}/rss.xml"
                ]
                
                news = []
                for rss_url in rss_urls:
                    news = await self.parser.parse_rss_feed(rss_url, source_name)
                    if news:
                        break
                
                # If RSS doesn't work, parse HTML
                if not news:
                    news = await self.parser.parse_generic_site(url, source_name)
                
                all_news.extend(news)
                logger.info(f"Собрано {len(news)} новостей с {source_name}")
                
            except Exception as e:
                logger.error(f"Ошибка при сборе с {source_name}: {e}")
                continue
        
        return all_news
    
    def filter_top_news(self, news_items: List[NewsItem], count: int = 5) -> List[NewsItem]:
        """Filtering and selecting top news"""
        # Keywords for prioritization
        priority_keywords = [
            'инвестиц', 'раунд', 'финансирован', 'стартап', 'запуск',
            'технолог', 'прорыв', 'экзит', 'IPO', 'венчур', 'фонд',
            'investment', 'funding', 'startup', 'launch', 'round',
            'million', 'billion', 'acquired', 'acquisition'
        ]
        
        # Calculating priority
        for item in news_items:
            score = 0
            text = (item.title + ' ' + item.description).lower()
            
            # Keyword Priority
            for keyword in priority_keywords:
                if keyword in text:
                    score += 10
            
            # Freshness priority (last 24 hours - more points)
            hours_old = (datetime.now() - item.pub_date).total_seconds() / 3600
            if hours_old < 24:
                score += 20 - hours_old
            
            item.priority_score = score
        
        # Sort by priority and date
        sorted_news = sorted(
            news_items,
            key=lambda x: (getattr(x, 'priority_score', 0), x.pub_date),
            reverse=True
        )
        
        return sorted_news[:count]
    
    async def get_top_news(self, count: int = 5) -> List[NewsItem]:
        """Receiving top news"""
        all_news = await self.collect_news()
        
        # Filtering new (raw) news
        new_news = [n for n in all_news if not self.storage.is_processed(n.url)]
        
        # Receiving top news
        top_news = self.filter_top_news(new_news, count)
        
        # Marking as processed
        for news in top_news:
            self.storage.add_processed(news.url)
        
        return top_news
    
    async def cleanup(self):
        """Resource cleaning"""
        await self.parser.close_session()


def format_news_message(news_items: List[NewsItem]) -> str:
    """Formatting news for sending to Telegram"""
    if not news_items:
        return "📭 На данный момент новых новостей не найдено."
    
    message = f"📰 <b>Топ-{len(news_items)} новостей стартап-сцены</b>\n"
    message += f"🕐 {datetime.now().strftime('%d.%m.%Y %H:%M')}\n\n"
    
    for i, news in enumerate(news_items, 1):
        message += f"<b>{i}. {news.title}</b>\n"
        message += f"📍 Источник: {news.source}\n"
        message += f"📝 {news.description[:200]}...\n"
        message += f"🔗 <a href='{news.url}'>Читать полностью</a>\n"
        message += f"⏰ {news.pub_date.strftime('%d.%m.%Y %H:%M')}\n\n"
    
    return message


# Global aggregator instance
aggregator = NewsAggregator()
chat_ids: Set[int] = set()  # Storage of chat IDs for mailing


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/start command handler"""
    chat_id = update.effective_chat.id
    chat_ids.add(chat_id)
    
    welcome_message = (
        "👋 <b>Добро пожаловать в агрегатор стартап-новостей!</b>\n\n"
        "Я буду ежедневно присылать вам подборку из 5 самых актуальных "
        "новостей из мира стартапов и технологий Центральной Азии.\n\n"
        "<b>Доступные команды:</b>\n"
        "/now - Получить актуальные новости прямо сейчас\n"
        "/start - Показать это сообщение\n\n"
        "⏰ Ежедневная рассылка: каждый день в 09:00 по Астане"
    )
    
    await update.message.reply_text(welcome_message, parse_mode='HTML')


async def now_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/now command handler"""
    await update.message.reply_text("🔄 Собираю свежие новости, подождите...")
    
    try:
        top_news = await aggregator.get_top_news(5)
        message = format_news_message(top_news)
        await update.message.reply_text(message, parse_mode='HTML', disable_web_page_preview=True)
    except telegram.error.TimedOut:
        await update.message.reply_text("❌ Telegram медленно отвечает. Попробуйте ещё раз через 1–2 минуты.")
    except Exception as e:
        logger.error(f"Ошибка в /now: {e}", exc_info=True)
        await update.message.reply_text("❌ Произошла ошибка при сборе новостей. Попробуйте позже."
        )


async def send_daily_digest(context: ContextTypes.DEFAULT_TYPE):
    """Sending a daily digest"""
    logger.info("The beginning of the formation of the daily digest")
    
    try:
        top_news = await aggregator.get_top_news(5)
        message = format_news_message(top_news)
        
        # Sending to all subscribers
        for chat_id in chat_ids:
            try:
                await context.bot.send_message(
                    chat_id=chat_id,
                    text=message,
                    parse_mode='HTML',
                    disable_web_page_preview=True
                )
                logger.info(f"The digest has been sent to the chat {chat_id}")
            except Exception as e:
                logger.error(f"Error sending to chat {chat_id}: {e}")
    
    except Exception as e:
        logger.error(f"Error generating digest: {e}")



async def main_async():
    """Asynchronous main function"""
    request = HTTPXRequest(
        connect_timeout=45.0,     # connecting
        read_timeout=120.0,       # reading the answer (2 minutes)
        write_timeout=120.0,      # sending a message
        pool_timeout=120.0,
    )
    
    application = Application.builder()\
        .token(TOKEN)\
        .request(request)\
        .build()
        
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("now", now_command))
    
    # Scheduler
    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        send_daily_digest,
        trigger=CronTrigger(hour=9, minute=0, timezone='Asia/Almaty'),
        args=[application],
        id='daily_digest'
    )
    
    # We launch the scheduler (now the event loop already exists)
    scheduler.start()
    logger.info("The scheduler has been launched.")
    
    logger.info("The bot is launched!")
    
    # Starting polling
    await application.initialize()
    await application.start()
    await application.updater.start_polling(
        allowed_updates=Update.ALL_TYPES,
        drop_pending_updates=True
    )
    
    # Keeping the bot alive
    await asyncio.Event().wait()  # or any other way to keep the loop alive


if __name__ == '__main__':
    try:
        asyncio.run(main_async())
    except KeyboardInterrupt:
        logger.info("The bot was stopped by the user")
    except Exception as e:
        logger.error(f"Critical error: {e}")
    finally:
        # Important: Stopping the scheduler and cleanup
        if 'scheduler' in locals() and scheduler.running:
            scheduler.shutdown(wait=False)
        asyncio.run(aggregator.cleanup())
