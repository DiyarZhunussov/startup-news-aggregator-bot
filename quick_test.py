#!/usr/bin/env python3
"""
A quick test of the bot's basic functions
"""
import sys
import asyncio
from pathlib import Path

# Colors for output
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

def print_header(text):
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*60}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{text:^60}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'='*60}{Colors.RESET}\n")

def print_success(text):
    print(f"{Colors.GREEN}✓ {text}{Colors.RESET}")

def print_error(text):
    print(f"{Colors.RED}✗ {text}{Colors.RESET}")

def print_info(text):
    print(f"{Colors.YELLOW}ℹ {text}{Colors.RESET}")

async def test_imports():
    """Dependency Import Test"""
    print_header("TEST 1: Checking dependencies")
    
    required_modules = [
        ('telegram', 'python-telegram-bot'),
        ('aiohttp', 'aiohttp'),
        ('bs4', 'beautifulsoup4'),
        ('feedparser', 'feedparser'),
        ('apscheduler', 'apscheduler'),
    ]
    
    all_ok = True
    for module, package in required_modules:
        try:
            __import__(module)
            print_success(f"{package} installed")
        except ImportError:
            print_error(f"{package} NOT installed!")
            all_ok = False
    
    return all_ok

async def test_file_structure():
    """File structure test"""
    print_header("TEST 2: Checking project files")
    
    required_files = [
        'startup_news_bot.py',
        'requirements.txt',
        'README.md',
        'USAGE.md',
        'ARCHITECTURE.md',
        'FAQ.md',
        'Dockerfile',
        'docker-compose.yml',
    ]
    
    all_ok = True
    for filename in required_files:
        filepath = Path(filename)
        if filepath.exists():
            size = filepath.stat().st_size / 1024
            print_success(f"{filename} found ({size:.1f} KB)")
        else:
            print_error(f"{filename} NOT found!")
            all_ok = False
    
    return all_ok

async def test_bot_config():
    """Testing the bot configuration"""
    print_header("TEST 3: Configuration Check")
    
    try:
        from startup_news_bot import TOKEN, aggregator
        
        if TOKEN and len(TOKEN) > 20:
            print_success(f"The bot token has been configured (length: {len(TOKEN)})")
        else:
            print_error("Bot token is not configured!")
            return False
        
        sources_count = len(aggregator.sources)
        if sources_count >= 13:
            print_success(f"News sources: {sources_count}")
        else:
            print_error(f"Not enough sources: {sources_count} (required 13)")
            return False
        
        print_success("The configuration is ok")
        return True
        
    except Exception as e:
        print_error(f"Error checking configuration: {e}")
        return False

async def test_parser():
    """Parser test (light version)"""
    print_header("TEST 4: Parser Check")
    
    try:
        from startup_news_bot import NewsAggregator
        
        print_info("Creating an aggregator instance...")
        aggregator = NewsAggregator()
        print_success("The aggregator has been created")
        
        print_info("Checking storage...")
        if aggregator.storage:
            print_success(f"Storage has been initialized ({len(aggregator.storage.processed_urls)} URL)")
        else:
            print_error("The storage is not initialized")
            return False
        
        print_success("The parser is ready to work.")
        return True
        
    except Exception as e:
        print_error(f"Parser check error: {e}")
        return False

async def main():
    """The main function of testing"""
    print(f"\n{Colors.BOLD}QUICK TEST OF STARTUP NEWS BOT{Colors.RESET}\n")
    
    results = []
    
    # Запуск тестов
    results.append(("Dependencies", await test_imports()))
    results.append(("File structure", await test_file_structure()))
    results.append(("Configuration", await test_bot_config()))
    results.append(("Parser", await test_parser()))
    
    # Итоги
    print_header("TEST RESULTS")
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = f"{Colors.GREEN}PASSED{Colors.RESET}" if result else f"{Colors.RED}FAILED{Colors.RESET}"
        print(f"{test_name:.<40} {status}")
    
    print(f"\n{Colors.BOLD}Tests passed: {passed}/{total}{Colors.RESET}")
    
    if passed == total:
        print(f"\n{Colors.GREEN}{Colors.BOLD}✓ ALL TESTS PASSED!{Colors.RESET}")
        print(f"{Colors.GREEN}The bot is ready to launch.{Colors.RESET}\n")
        print(f"{Colors.YELLOW}Next step:{Colors.RESET}")
        print(f"  python startup_news_bot.py")
        return 0
    else:
        print(f"\n{Colors.RED}{Colors.BOLD}SOME TESTS FAILED{Colors.RESET}")
        print(f"{Colors.RED}Please fix any errors before running the bot.{Colors.RESET}\n")
        print(f"{Colors.YELLOW}Install dependencies:{Colors.RESET}")
        print(f"  pip install -r requirements.txt")
        return 1

if __name__ == '__main__':
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}Testing was interrupted by the user{Colors.RESET}")
        sys.exit(1)
    except Exception as e:
        print(f"\n{Colors.RED}Critical error: {e}{Colors.RESET}")
        sys.exit(1)