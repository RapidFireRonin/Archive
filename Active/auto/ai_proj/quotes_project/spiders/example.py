import scrapy

# spider.py
from scrapy_llm.config import LLM_EXTRACTED_DATA_KEY
from scraper.models import ResponseModel

class MySpider(scrapy.Spider):
    name = 'my_spider'
    response_model = ResponseModel # set the response model as an attribute on the spider class if not set in settings
    
    def parse(self, response):
        extracted_data = response.request.meta.get(LLM_EXTRACTED_DATA_KEY)
        