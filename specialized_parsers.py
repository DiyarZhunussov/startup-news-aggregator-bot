"""
Specialized parsers for specific news websites
"""
from typing import List
from datetime import datetime
from bs4 import BeautifulSoup
import logging

logger = logging.getLogger(__name__)


class SiteSpecificParsers:
    """A collection of specialized parsers for specific websites"""
    
    @staticmethod
    async def parse_forbes_kz(parser, url: str) -> List:
        """Parser for forbes.kz"""
        from startup_news_bot import NewsItem
        news_items = []
        
        try:
            html = await parser.fetch_page(url + '/tech')
            if not html:
                return news_items
            
            soup = BeautifulSoup(html, 'html.parser')
            articles = soup.select('article, .article-item, .news-item')[:10]
            
            for article in articles:
                try:
                    title_elem = article.find(['h2', 'h3', 'h4'])
                    if not title_elem:
                        continue
                    
                    link = article.find('a', href=True)
                    if not link:
                        continue
                    
                    article_url = link['href']
                    if not article_url.startswith('http'):
                        article_url = url + article_url
                    
                    if parser.storage.is_processed(article_url):
                        continue
                    
                    desc = article.find('p')
                    description = desc.get_text(strip=True) if desc else ''
                    
                    news_items.append(NewsItem(
                        title=title_elem.get_text(strip=True),
                        url=article_url,
                        description=description[:300],
                        pub_date=datetime.now(),
                        source='Forbes.kz'
                    ))
                except Exception as e:
                    logger.error(f"Error parsing Forbes element: {e}")
                    continue
        except Exception as e:
            logger.error(f"Forbes parsing error: {e}")
        
        return news_items
    
    @staticmethod
    async def parse_kursiv_media(parser, url: str) -> List:
        """Parser for kursiv.media"""
        from startup_news_bot import NewsItem
        news_items = []
        
        try:
            html = await parser.fetch_page(url + '/tech')
            if not html:
                return news_items
            
            soup = BeautifulSoup(html, 'html.parser')
            articles = soup.select('article, .post-item')[:10]
            
            for article in articles:
                try:
                    title_elem = article.find(['h2', 'h3', 'a'])
                    if not title_elem:
                        continue
                    
                    link = article.find('a', href=True)
                    if not link:
                        continue
                    
                    article_url = link['href']
                    if not article_url.startswith('http'):
                        article_url = url + article_url
                    
                    if parser.storage.is_processed(article_url):
                        continue
                    
                    desc = article.find('p')
                    description = desc.get_text(strip=True) if desc else ''
                    
                    news_items.append(NewsItem(
                        title=title_elem.get_text(strip=True),
                        url=article_url,
                        description=description[:300],
                        pub_date=datetime.now(),
                        source='Kursiv.media'
                    ))
                except Exception as e:
                    logger.error(f"Error parsing Kursiv element: {e}")
                    continue
        except Exception as e:
            logger.error(f"Kursiv parsing error: {e}")
        
        return news_items
    
    @staticmethod
    async def parse_weproject(parser, url: str) -> List:
        """Parser for weproject.media"""
        from startup_news_bot import NewsItem
        news_items = []
        
        try:
            # RSS attempt
            rss_url = url + '/feed'
            news_items = await parser.parse_rss_feed(rss_url, 'WeProject.media')
            
            if news_items:
                return news_items
            
            # If RSS doesn't work, parse HTML
            html = await parser.fetch_page(url)
            if not html:
                return news_items
            
            soup = BeautifulSoup(html, 'html.parser')
            articles = soup.select('article')[:10]
            
            for article in articles:
                try:
                    title_elem = article.find(['h2', 'h3'])
                    if not title_elem:
                        continue
                    
                    link = title_elem.find('a', href=True) or article.find('a', href=True)
                    if not link:
                        continue
                    
                    article_url = link['href']
                    if not article_url.startswith('http'):
                        article_url = url + article_url
                    
                    if parser.storage.is_processed(article_url):
                        continue
                    
                    desc = article.find('p')
                    description = desc.get_text(strip=True) if desc else ''
                    
                    news_items.append(NewsItem(
                        title=title_elem.get_text(strip=True),
                        url=article_url,
                        description=description[:300],
                        pub_date=datetime.now(),
                        source='WeProject.media'
                    ))
                except Exception as e:
                    logger.error(f"Error parsing WeProject element: {e}")
                    continue
        except Exception as e:
            logger.error(f"WeProject parsing error: {e}")
        
        return news_items
    
    @staticmethod
    async def parse_astanahub(parser, url: str) -> List:
        """Parser for astanahub.com"""
        from startup_news_bot import NewsItem
        news_items = []
        
        try:
            news_url = url + '/ru/news'
            html = await parser.fetch_page(news_url)
            if not html:
                return news_items
            
            soup = BeautifulSoup(html, 'html.parser')
            articles = soup.select('.news-card, article, .post-item')[:10]
            
            for article in articles:
                try:
                    title_elem = article.find(['h2', 'h3', 'h4'])
                    if not title_elem:
                        continue
                    
                    link = article.find('a', href=True)
                    if not link:
                        continue
                    
                    article_url = link['href']
                    if not article_url.startswith('http'):
                        article_url = url + article_url
                    
                    if parser.storage.is_processed(article_url):
                        continue
                    
                    desc = article.find('p')
                    description = desc.get_text(strip=True) if desc else ''
                    
                    news_items.append(NewsItem(
                        title=title_elem.get_text(strip=True),
                        url=article_url,
                        description=description[:300],
                        pub_date=datetime.now(),
                        source='AstanaHub'
                    ))
                except Exception as e:
                    logger.error(f"Error parsing AstanaHub element: {e}")
                    continue
        except Exception as e:
            logger.error(f"AstanaHub parsing error: {e}")
        
        return news_items


# Map of specialized parsers
SPECIALIZED_PARSERS = {
    'https://forbes.kz': SiteSpecificParsers.parse_forbes_kz,
    'https://kursiv.media': SiteSpecificParsers.parse_kursiv_media,
    'https://weproject.media': SiteSpecificParsers.parse_weproject,
    'https://astanahub.com': SiteSpecificParsers.parse_astanahub,
}