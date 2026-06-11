# quotes_project/settings.py

BOT_NAME = 'quotes_project'
SPIDER_MODULES = ['quotes_project.spiders']
NEWSPIDER_MODULE = 'quotes_project.spiders'

# Use our Pydantic model by default
LLM_RESPONSE_MODEL = 'quotes_project.models.QuoteModel'

DOWNLOADER_MIDDLEWARES = {
    'scrapy_llm.handler.LlmExtractorMiddleware': 543,
}

# Optional LLM tuning
LLM_MODEL = 'gpt-4-turbo'
LLM_MODEL_TEMPERATURE = 0.0
