import asyncio
import logging
from datetime import datetime
from typing import List, Dict, Set
import json
import os
from pathlib import Path

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
import aiohttp
from bs4 import BeautifulSoup
import feedparser
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

# For webhook server
from aiohttp import web

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Токен бота из переменных окружения
TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', 'YOUR_TOKEN')

# Webhook settings для Render
WEBHOOK_ENABLED = os.getenv('WEBHOOK_ENABLED', 'true').lower() == 'true'
RENDER_EXTERNAL_URL = os.getenv('RENDER_EXTERNAL_URL', '')  # Ваш URL на Render
PORT = int(os.getenv('PORT', 10000))

# Файл для хранения обработанных новостей
STORAGE_FILE = Path("processed_news.json")


class NewsItem:
    """Класс для представления новости"""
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
    """Класс для хранения и управления обработанными новостями"""
    def __init__(self, storage_file: Path):
        self.storage_file = storage_file
        self.processed_urls: Set[str] = set()
        self.load()
    
    def load(self):
        """Загрузка обработанных URL из файла"""
        if self.storage_file.exists():
            try:
                with open(self.storage_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.processed_urls = set(data.get('processed_urls', []))
                logger.info(f"Загружено {len(self.processed_urls)} обработанных URL")
            except Exception as e:
                logger.error(f"Ошибка при загрузке хранилища: {e}")
                self.processed_urls = set()
    
    def save(self):
        """Сохранение обработанных URL в файл"""
        try:
            with open(self.storage_file, 'w', encoding='utf-8') as f:
                json.dump({'processed_urls': list(self.processed_urls)}, f, ensure_ascii=False, indent=2)
            logger.info(f"Сохранено {len(self.processed_urls)} обработанных URL")
        except Exception as e:
            logger.error(f"Ошибка при сохранении хранилища: {e}")
    
    def is_processed(self, url: str) -> bool:
        """Проверка, была ли новость уже обработана"""
        return url in self.processed_urls
    
    def add_processed(self, url: str):
        """Добавление URL в список обработанных"""
        self.processed_urls.add(url)
        self.save()


class NewsParser:
    """Базовый класс парсера новостей"""
    def __init__(self, storage: NewsStorage):
        self.storage = storage
        self.session = None
    
    async def init_session(self):
        """Инициализация HTTP сессии"""
        if self.session is None:
            self.session = aiohttp.ClientSession(
                headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
            )
    
    async def close_session(self):
        """Закрытие HTTP сессии"""
        if self.session:
            await self.session.close()
            self.session = None
    
    async def fetch_page(self, url: str) -> str:
        """Получение HTML страницы"""
        await self.init_session()
        try:
            async with self.session.get(url, timeout=30) as response:
                if response.status == 200:
                    return await response.text()
                logger.warning(f"Статус {response.status} для {url}")
        except Exception as e:
            logger.error(f"Ошибка при загрузке {url}: {e}")
        return ""
    
    async def parse_generic_site(self, url: str, source_name: str) -> List[NewsItem]:
        """Общий парсер для сайтов со стандартной структурой"""
        news_items = []
        html = await self.fetch_page(url)
        if not html:
            return news_items
        
        soup = BeautifulSoup(html, 'html.parser')
        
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
        
        for article in articles[:15]:
            try:
                title_elem = article.find(['h1', 'h2', 'h3', 'h4'])
                if not title_elem:
                    continue
                
                title = title_elem.get_text(strip=True)
                
                link_elem = article.find('a', href=True)
                if not link_elem:
                    link_elem = title_elem.find_parent('a', href=True)
                if not link_elem:
                    continue
                
                article_url = link_elem['href']
                if not article_url.startswith('http'):
                    from urllib.parse import urljoin
                    article_url = urljoin(url, article_url)
                
                if self.storage.is_processed(article_url):
                    continue
                
                desc_elem = article.find(['p', '.excerpt', '.description', '[class*="excerpt"]'])
                description = desc_elem.get_text(strip=True) if desc_elem else title
                
                pub_date = datetime.now()
                
                news_item = NewsItem(
                    title=title,
                    url=article_url,
                    description=description[:300],
                    pub_date=pub_date,
                    source=source_name
                )
                news_items.append(news_item)
                
            except Exception as e:
                logger.error(f"Ошибка при парсинге статьи с {source_name}: {e}")
                continue
        
        return news_items
    
    async def parse_rss_feed(self, feed_url: str, source_name: str) -> List[NewsItem]:
        """Парсинг RSS ленты"""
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
                    
                    soup = BeautifulSoup(description, 'html.parser')
                    description = soup.get_text(strip=True)[:300]
                    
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
                    logger.error(f"Ошибка при парсинге RSS элемента: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"Ошибка при парсинге RSS {feed_url}: {e}")
        
        return news_items


class NewsAggregator:
    """Главный класс для агрегации новостей"""
    def __init__(self):
        self.storage = NewsStorage(STORAGE_FILE)
        self.parser = NewsParser(self.storage)
        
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
        """Сбор новостей со всех источников"""
        all_news = []
        
        for url, source_name in self.sources:
            logger.info(f"Парсинг {source_name}...")
            try:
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
                
                if not news:
                    news = await self.parser.parse_generic_site(url, source_name)
                
                all_news.extend(news)
                logger.info(f"Собрано {len(news)} новостей с {source_name}")
                
            except Exception as e:
                logger.error(f"Ошибка при сборе с {source_name}: {e}")
                continue
        
        return all_news
    
    def filter_top_news(self, news_items: List[NewsItem], count: int = 5) -> List[NewsItem]:
        """Фильтрация и отбор топ-новостей"""
        priority_keywords = [
            'инвестиц', 'раунд', 'финансирован', 'стартап', 'запуск',
            'технолог', 'прорыв', 'экзит', 'IPO', 'венчур', 'фонд',
            'investment', 'funding', 'startup', 'launch', 'round',
            'million', 'billion', 'acquired', 'acquisition'
        ]
        
        for item in news_items:
            score = 0
            text = (item.title + ' ' + item.description).lower()
            
            for keyword in priority_keywords:
                if keyword in text:
                    score += 10
            
            hours_old = (datetime.now() - item.pub_date).total_seconds() / 3600
            if hours_old < 24:
                score += 20 - hours_old
            
            item.priority_score = score
        
        sorted_news = sorted(
            news_items,
            key=lambda x: (getattr(x, 'priority_score', 0), x.pub_date),
            reverse=True
        )
        
        return sorted_news[:count]
    
    async def get_top_news(self, count: int = 5) -> List[NewsItem]:
        """Получение топ-новостей"""
        all_news = await self.collect_news()
        new_news = [n for n in all_news if not self.storage.is_processed(n.url)]
        top_news = self.filter_top_news(new_news, count)
        
        for news in top_news:
            self.storage.add_processed(news.url)
        
        return top_news
    
    async def cleanup(self):
        """Очистка ресурсов"""
        await self.parser.close_session()


def format_news_message(news_items: List[NewsItem]) -> str:
    """Форматирование новостей для отправки в Telegram"""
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


# Глобальные переменные
aggregator = NewsAggregator()
chat_ids: Set[int] = set()
application = None
scheduler = None


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /start"""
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
    """Обработчик команды /now"""
    await update.message.reply_text("🔄 Собираю свежие новости, подождите...")
    
    try:
        top_news = await aggregator.get_top_news(5)
        message = format_news_message(top_news)
        await update.message.reply_text(message, parse_mode='HTML', disable_web_page_preview=True)
    except Exception as e:
        logger.error(f"Ошибка при получении новостей: {e}")
        await update.message.reply_text(
            "❌ Произошла ошибка при сборе новостей. Попробуйте позже."
        )


async def send_daily_digest(context: ContextTypes.DEFAULT_TYPE):
    """Отправка ежедневного дайджеста"""
    logger.info("Начало формирования ежедневного дайджеста")
    
    try:
        top_news = await aggregator.get_top_news(5)
        message = format_news_message(top_news)
        
        for chat_id in chat_ids:
            try:
                await context.bot.send_message(
                    chat_id=chat_id,
                    text=message,
                    parse_mode='HTML',
                    disable_web_page_preview=True
                )
                logger.info(f"Дайджест отправлен в чат {chat_id}")
            except Exception as e:
                logger.error(f"Ошибка при отправке в чат {chat_id}: {e}")
    
    except Exception as e:
        logger.error(f"Ошибка при формировании дайджеста: {e}")


# Webhook handler для Render
async def webhook_handler(request):
    """Обработка входящих webhook запросов от Telegram"""
    try:
        data = await request.json()
        update = Update.de_json(data, application.bot)
        await application.process_update(update)
        return web.Response(text="OK")
    except Exception as e:
        logger.error(f"Ошибка в webhook: {e}")
        return web.Response(status=500)


async def health_check(request):
    """Health check для Render (не дает засыпать)"""
    return web.Response(text="Bot is running!")


def main():
    """Главная функция запуска бота"""
    global application, scheduler
    
    # Создание приложения
    application = Application.builder().token(TOKEN).build()
    
    # Регистрация обработчиков команд
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("now", now_command))
    
    if WEBHOOK_ENABLED and RENDER_EXTERNAL_URL:
        # Режим WEBHOOK для Render
        logger.info(f"Запуск в режиме WEBHOOK на порту {PORT}")
        logger.info(f"URL: {RENDER_EXTERNAL_URL}")
        
        # Создаем aiohttp приложение
        app = web.Application()
        app.router.add_post(f'/webhook/{TOKEN}', webhook_handler)
        app.router.add_get('/health', health_check)
        app.router.add_get('/', health_check)
        
        async def startup(app_context):
            """Запуск при старте сервера"""
            global scheduler
            
            # Инициализация бота
            await application.initialize()
            await application.start()
            
            # Устанавливаем webhook
            webhook_url = f"{RENDER_EXTERNAL_URL}/webhook/{TOKEN}"
            await application.bot.set_webhook(url=webhook_url)
            logger.info(f"Webhook установлен: {webhook_url}")
            
            # ВАЖНО: Планировщик запускаем ТОЛЬКО после того как event loop уже работает
            scheduler = AsyncIOScheduler()
            scheduler.add_job(
                send_daily_digest,
                trigger=CronTrigger(hour=9, minute=0, timezone='Asia/Almaty'),
                args=[application],
                id='daily_digest'
            )
            scheduler.start()
            logger.info("Планировщик запущен")
        
        async def cleanup(app_context):
            """Очистка при остановке"""
            if scheduler and scheduler.running:
                scheduler.shutdown()
            await application.stop()
            await application.shutdown()
            await aggregator.cleanup()
        
        app.on_startup.append(startup)
        app.on_cleanup.append(cleanup)
        
        # Запуск web сервера
        web.run_app(app, host='0.0.0.0', port=PORT)
        
    else:
        # Режим POLLING для локального запуска
        logger.info("Запуск в режиме POLLING (локальный)")
        
        # Для polling планировщик тоже нужно запускать правильно
        scheduler = AsyncIOScheduler()
        scheduler.add_job(
            send_daily_digest,
            trigger=CronTrigger(hour=9, minute=0, timezone='Asia/Almaty'),
            args=[application],
            id='daily_digest'
        )
        scheduler.start()
        logger.info("Планировщик запущен")
        
        # Запуск polling (он сам создаст event loop)
        application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        logger.info("Бот остановлен пользователем")
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}", exc_info=True)
