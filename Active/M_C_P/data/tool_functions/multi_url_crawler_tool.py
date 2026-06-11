from agents import function_tool
from typing import TypedDict, List
import asyncio
import nest_asyncio  # <--- KEY PART
from crawl4ai import AsyncWebCrawler
from crawl4ai.async_configs import BrowserConfig, CrawlerRunConfig


class CrawlToolInput(TypedDict):
    urls: List[str]


@function_tool
def multi_url_crawler_tool(input_data: CrawlToolInput) -> str:
    urls = input_data.get("urls", [])
    if not urls:
        return "No URLs provided."

    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # ✅ patch and reuse the loop safely
            nest_asyncio.apply()
            coro = batch_mode_crawl(urls)
            return loop.run_until_complete(coro)
        else:
            return loop.run_until_complete(batch_mode_crawl(urls))
    except Exception as e:
        import traceback
        traceback.print_exc()
        return f"Error while crawling: {e}"


async def batch_mode_crawl(urls: List[str]) -> str:
    config = CrawlerRunConfig(stream=False)
    async with AsyncWebCrawler(config=BrowserConfig(verbose=True)) as crawler:
        results = await crawler.arun_many(urls=urls, config=config)

        lines = []
        for res in results:
            if res.success:
                lines.append(f"✅ {res.url}\n{res.markdown[:500]}")
            else:
                lines.append(f"❌ {res.url} failed: {res.error_message}")
        return "\n\n---\n\n".join(lines)
