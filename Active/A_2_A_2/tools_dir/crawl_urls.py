def crawl_urls(urls: list[str], instruction: str) -> dict[str, str]:
    """
    Uses Crawl4AI to fetch multiple URLs in parallel with memory-adaptive dispatching.

    Args:
      urls (list[str]): The list of URLs to crawl.
      instruction (str): What to extract, e.g. "first paragraph".

    Returns:
      dict[str, str]: Mapping URL → extracted snippet or error.
    """
    import asyncio
    from crawl4ai import AsyncWebCrawler, CrawlerRunConfig, CacheMode
    from crawl4ai.async_dispatcher import MemoryAdaptiveDispatcher
    from crawl4ai import RateLimiter

    dispatcher = MemoryAdaptiveDispatcher(
        memory_threshold_percent=80.0,
        check_interval=1.0,
        max_session_permit=5,
        rate_limiter=RateLimiter(base_delay=(1.0, 2.0), max_delay=30.0)
    )

    run_config = CrawlerRunConfig(
        cache_mode=CacheMode.BYPASS,
        stream=True
    )

    async def _crawl():
        async with AsyncWebCrawler() as crawler:
            results = {}
            async for res in await crawler.arun_many(
                urls=urls,
                config=run_config,
                dispatcher=dispatcher
            ):
                if res.success:
                    text = getattr(res, 'text', '') or getattr(res, 'content', '')
                    results[res.url] = text[:500]
                else:
                    results[res.url] = f"ERROR: {res.error_message}"
            return results

    return asyncio.run(_crawl())
