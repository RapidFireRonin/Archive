# run_quotes.py

from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings

# 1. import your spider
from quotes_project.spiders.quotes_spider import QuotesSpider

def main():
    # 2. grab settings from settings.py
    settings = get_project_settings()
    
    # 3. create and configure the crawler process
    process = CrawlerProcess(settings)
    
    # 4. tell it which spider to run
    process.crawl(QuotesSpider)
    
    # 5. start the crawling (this will block until finished)
    process.start()

if __name__ == '__main__':
    main()
