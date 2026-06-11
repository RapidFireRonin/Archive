import scrapy


class IndianaJonesSpider(scrapy.Spider):
    name = "indiana_jones"
    allowed_domains = ["en.wikipedia.org"]
    start_urls = ["https://en.wikipedia.org"]

    def parse(self, response):
        pass
