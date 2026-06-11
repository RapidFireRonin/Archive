# quotes_project/spiders/quotes_spider.py

import scrapy
from scrapy_llm.config import LLM_EXTRACTED_DATA_KEY, LLM_RESPONSE_MODEL_KEY
from quotes_project.models import QuoteModel

class QuotesSpider(scrapy.Spider):
    name = 'quotes'
    start_urls = ['http://quotes.toscrape.com/page/1/']

    def start_requests(self):
        for url in self.start_urls:
            # explicitly pass our model (could also rely on settings.py default)
            yield scrapy.Request(
                url,
                callback=self.parse,
                meta={LLM_RESPONSE_MODEL_KEY: QuoteModel}
            )

    def parse(self, response):
        # Grab the list of Pydantic instances the middleware extracted:
        extracted: list[QuoteModel] = response.request.meta.get(LLM_EXTRACTED_DATA_KEY, [])
        if not extracted:
            self.logger.warning("LLM returned no quotes on %s", response.url)
        for quote in extracted:
            yield quote.dict()

        # follow “Next” link
        next_sel = response.css('li.next a::attr(href)').get()
        if next_sel:
            next_url = response.urljoin(next_sel)
            yield scrapy.Request(
                next_url,
                callback=self.parse,
                meta={LLM_RESPONSE_MODEL_KEY: QuoteModel}
            )
