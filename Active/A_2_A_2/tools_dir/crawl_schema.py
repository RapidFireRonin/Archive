def crawl_schema(
    urls: list[str],
    schema_json: dict,
    instruction: str,
    provider: str | None = None,
    api_token_env: str | None = None
) -> dict[str, object]:
    """
    Uses Crawl4AI + LLMExtractionStrategy to fetch a URL and extract via JSON Schema.

    Args:
      urls: list of page URLs to crawl.
      schema_json: a JSON Schema dict defining the desired output structure.
      instruction: what to extract from the page(s).
      provider: (optional) LLM provider identifier, e.g. 'openai/gpt-4o'.
      api_token_env: (optional) name of the env var holding the API key.

    Returns:
      A dict mapping each URL to either the parsed JSON output or an error message.
    """
    import os, asyncio, json, pathlib
    from dotenv import load_dotenv
    from crawl4ai import AsyncWebCrawler, LLMConfig, LLMExtractionStrategy
    from crawl4ai import CrawlerRunConfig, CacheMode

    # 1) explicitly load your .env so OPENAI_API_KEY is available
    env_path = pathlib.Path(__file__).parent.parent / ".env"
    load_dotenv(dotenv_path=env_path)

    provider = provider or 'openai/gpt-4o'
    api_token_env = api_token_env or 'OPENAI_API_KEY'
    api_token = os.getenv(api_token_env)
    if not api_token:
        return {u: {'error': f'no API key in env var {api_token_env}'} for u in urls}

    async def _crawl():
        async with AsyncWebCrawler() as crawler:
            result = await crawler.arun(
                url=urls[0],
                word_count_threshold=20,
                extraction_strategy=LLMExtractionStrategy(
                    llm_config=LLMConfig(provider=provider, api_token=api_token),
                    schema=schema_json,
                    extraction_type='schema',
                    instruction=instruction
                )
            )
            out = result.extracted_content
            if not out:
                return {urls[0]: {'error': 'no content returned'}}
            try:
                return {urls[0]: json.loads(out)}
            except Exception as e:
                return {urls[0]: {'error': f'JSON parse failed: {e}'}}

    return asyncio.run(_crawl())
