#!/usr/bin/env python3
"""
A test script for checking the news parser's operation
"""
import asyncio
from startup_news_bot import NewsAggregator, format_news_message
import logging

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

async def test_parser():
    """Testing the parser"""
    print("=" * 60)
    print("TESTING THE NEWS AGGREGATOR")
    print("=" * 60)
    print()
    
    aggregator = NewsAggregator()
    
    print("📡 Starting to collect news from all sources...")
    print()
    
    try:
        # News gathering
        all_news = await aggregator.collect_news()
        
        print(f"✅ Total news collected: {len(all_news)}")
        print()
        
        # Grouping by sources
        sources_stats = {}
        for news in all_news:
            sources_stats[news.source] = sources_stats.get(news.source, 0) + 1
        
        print("📊 Statistics by source:")
        for source, count in sorted(sources_stats.items(), key=lambda x: x[1], reverse=True):
            print(f"  • {source}: {count} news")
        print()
        
        # Получение топ-5
        print("🔝 Top 5 news items by relevance:")
        print()
        top_news = aggregator.filter_top_news(all_news, 5)
        
        for i, news in enumerate(top_news, 1):
            print(f"{i}. {news.title}")
            print(f"   Source: {news.source}")
            print(f"   URL: {news.url}")
            print(f"   Date: {news.pub_date.strftime('%d.%m.%Y %H:%M')}")
            print(f"   Description: {news.description[:100]}...")
            print()
        
        # Message formatting
        print("=" * 60)
        print("EXAMPLE OF A TELEGRAM MESSAGE:")
        print("=" * 60)
        message = format_news_message(top_news)
        # Removing HTML tags for console output
        import re
        clean_message = re.sub('<[^<]+?>', '', message)
        print(clean_message)
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        await aggregator.cleanup()
        print()
        print("✅ Testing completed")

if __name__ == '__main__':
    asyncio.run(test_parser())