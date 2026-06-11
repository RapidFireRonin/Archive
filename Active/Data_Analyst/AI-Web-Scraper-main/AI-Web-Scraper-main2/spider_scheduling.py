"""
spider_scheduling.py

Version: 1.0

A feature-rich module that provides:
1) Configurable spider/crawler (BFS or DFS, concurrency, stealth, robots.txt checks).
2) Automated scheduling for scraping tasks via APScheduler.
3) Export utilities to SQL Server or Excel.
4) WorkflowManager to save/load recurring scraping tasks for future reuse.

Usage:
    python spider_scheduling.py

    Or import in your own script:
        from spider_scheduling import (
            spider_scrape,
            ScrapeScheduler,
            export_results_to_excel,
            export_results_to_sqlserver,
            WorkflowManager,
        )
"""

import os
import json
import random
import requests
import time
import re
from urllib.parse import urljoin, urlparse
from concurrent.futures import ThreadPoolExecutor, as_completed

# HTML parser
from lxml import html

# Optional stealth: pip install playwright playwright-stealth
try:
    from playwright.sync_api import sync_playwright
    from playwright_stealth import stealth_sync
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False

# Optional scheduling: pip install APScheduler
try:
    from apscheduler.schedulers.background import BackgroundScheduler
    APSCHEDULER_AVAILABLE = True
except ImportError:
    APSCHEDULER_AVAILABLE = False

# Optional: pip install openpyxl for Excel export
try:
    import openpyxl
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False

# Optional: pip install pyodbc for SQL Server export
try:
    import pyodbc
    PYODBC_AVAILABLE = True
except ImportError:
    PYODBC_AVAILABLE = False

###############################################################################
# DEFAULT CONFIG
###############################################################################

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
    " AppleWebKit/537.36 (KHTML, like Gecko) Chrome/60.0.3112.113 Safari/537.36",
    "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:52.0)"
    " Gecko/20100101 Firefox/52.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_13_6)"
    " AppleWebKit/605.1.15 (KHTML, like Gecko) Version/11.1.2 Safari/605.1.15",
]

DEFAULT_SPIDER_CONFIG = {
    "use_stealth": False,        # If True and Playwright + stealth installed, fetch pages stealthily
    "max_depth": 1,              # Maximum crawl depth
    "concurrency": 1,            # Number of concurrent threads
    "search_strategy": "dfs",    # "dfs" or "bfs"
    "obey_robots_txt": False,    # If True, parse robots.txt and skip disallowed paths
    "proxy_list": None,          # List of proxies (e.g. ["http://1.2.3.4:8080", ...]) or None
    "random_user_agent": True,   # Randomize user-agent per request
    "skip_file_extensions": [     # File extensions to skip
        ".pdf", ".jpg", ".png", ".gif", ".jpeg", ".zip", ".exe", ".svg", ".mp4"
    ],
    "timeout": 10,               # Request timeout seconds
    "include_subdomains": False,  # If True, allow subdomains
    "verbose": True              # If True, print detailed logs
}

###############################################################################
# HELPER LOG FUNCTION
###############################################################################

def _print_verbose(config, *args):
    """Print messages only if verbose mode is on."""
    if config.get("verbose"):
        print(*args)

###############################################################################
# ROBOTS.TXT FETCHING AND PARSING
###############################################################################

def _fetch_robots_txt_stealth(url: str, config: dict) -> str:
    """Fetches robots.txt using Playwright + stealth. Returns content or empty on error."""
    if not PLAYWRIGHT_AVAILABLE:
        _print_verbose(config, "[WARN] Playwright or playwright-stealth not installed.")
        return ""

    parsed = urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"

    _print_verbose(config, "[INFO] Attempt stealth robots.txt fetch:", robots_url)
    chosen_ua = random.choice(USER_AGENTS) if config["random_user_agent"] else USER_AGENTS[0]

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, args=["--disable-blink-features=AutomationControlled"])
            context = browser.new_context(user_agent=chosen_ua)
            page = context.new_page()
            stealth_sync(page)
            page.goto(robots_url, timeout=config["timeout"] * 1000, wait_until="domcontentloaded")
            content = page.content()
            browser.close()

            if "<html" in content.lower():
                _print_verbose(config, "[WARN] robots.txt request returned HTML. Possibly no valid robots.txt.")
                return ""
            return content
    except Exception as e:
        _print_verbose(config, "[ERROR] Stealth fetch for robots.txt failed:", e)
        return ""

def _fetch_robots_txt_requests(url: str, config: dict) -> str:
    """Fetches robots.txt using requests. Returns content or empty on error."""
    parsed = urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    chosen_ua = random.choice(USER_AGENTS) if config["random_user_agent"] else USER_AGENTS[0]

    _print_verbose(config, "[INFO] Attempt robots.txt fetch via requests:", robots_url)
    proxy = None
    if config["proxy_list"]:
        proxy = random.choice(config["proxy_list"])

    try:
        resp = requests.get(
            robots_url,
            headers={"User-Agent": chosen_ua, "Accept-Language": "en-US,en;q=0.9"},
            timeout=config["timeout"],
            proxies={"http": proxy, "https": proxy} if proxy else None
        )
        resp.raise_for_status()
        if "<html" in resp.text.lower():
            _print_verbose(config, "[WARN] Received HTML instead of valid robots.txt.")
            return ""
        return resp.text
    except requests.RequestException as e:
        _print_verbose(config, "[ERROR] Requests fetch for robots.txt failed:", e)
        return ""

def get_robots_txt(url: str, config: dict = None) -> str:
    """
    High-level function to fetch robots.txt.
    If config['use_stealth'] = True and Playwright is available -> stealth fetch,
    else -> requests.
    Returns robots.txt content or empty string if none found.
    """
    if config is None:
        config = DEFAULT_SPIDER_CONFIG

    if config.get("use_stealth") and PLAYWRIGHT_AVAILABLE:
        content = _fetch_robots_txt_stealth(url, config)
    else:
        content = _fetch_robots_txt_requests(url, config)

    if not content.strip():
        _print_verbose(config, "[INFO] No valid robots.txt found or blocked.")
    else:
        _print_verbose(config, f"[INFO] robots.txt fetched, size={len(content)} chars")

    return content

def parse_robots_txt(robots_text: str, user_agent: str = "*") -> dict:
    """
    Parse robots.txt to find disallow/allow rules for a given user-agent.
    Returns { "disallow": [...], "allow": [...] }.
    """
    disallows = []
    allows = []
    lines = robots_text.splitlines()
    relevant = False

    for line in lines:
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        if line.lower().startswith('user-agent:'):
            ua_value = line.split(':', 1)[1].strip()
            relevant = (ua_value == user_agent or ua_value == '*')
        elif relevant:
            if line.lower().startswith('disallow:'):
                path = line.split(':', 1)[1].strip()
                if path:
                    disallows.append(path)
            elif line.lower().startswith('allow:'):
                path = line.split(':', 1)[1].strip()
                if path:
                    allows.append(path)
    return {"disallow": disallows, "allow": allows}

def is_allowed_by_robots(url: str, rules: dict) -> bool:
    """
    Checks if URL is allowed under the parsed robots.txt rules.
    This is a basic approach. More advanced logic might require deeper pattern checks.
    """
    parsed = urlparse(url)
    path = parsed.path or "/"

    for pattern in rules["disallow"]:
        if path.startswith(pattern):
            # If there's an 'allow' pattern that is more specific, override the disallow
            for ap in rules["allow"]:
                if path.startswith(ap):
                    return True
            return False
    return True

###############################################################################
# PAGE FETCHING
###############################################################################

def _fetch_page(url: str, config: dict) -> str:
    """
    Fetches page HTML either via requests or stealth.
    Returns the HTML text or empty string on failure.
    """
    chosen_ua = random.choice(USER_AGENTS) if config["random_user_agent"] else USER_AGENTS[0]
    proxy = None
    if config["proxy_list"]:
        proxy = random.choice(config["proxy_list"])

    if config.get("use_stealth") and PLAYWRIGHT_AVAILABLE:
        try:
            _print_verbose(config, f"[INFO] Stealth fetching: {url}")
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True, args=["--disable-blink-features=AutomationControlled"])
                context = browser.new_context(user_agent=chosen_ua)
                page = context.new_page()
                stealth_sync(page)
                page.goto(url, timeout=config["timeout"] * 1000, wait_until="domcontentloaded")
                content = page.content()
                browser.close()
                return content
        except Exception as e:
            _print_verbose(config, f"[ERROR] Stealth fetch failed: {url}: {e}")
            return ""
    else:
        # Plain requests fallback
        try:
            _print_verbose(config, f"[INFO] Requests fetching: {url}")
            resp = requests.get(
                url,
                headers={"User-Agent": chosen_ua, "Accept-Language": "en-US,en;q=0.9"},
                timeout=config["timeout"],
                proxies={"http": proxy, "https": proxy} if proxy else None
            )
            resp.raise_for_status()
            return resp.text
        except Exception as e:
            _print_verbose(config, f"[ERROR] Requests fetch failed for {url}: {e}")
            return ""

###############################################################################
# SPIDER / CRAWLER
###############################################################################

def spider_scrape(url: str, config: dict = None, visited=None, robots_rules=None) -> dict:
    """
    Recursively crawls internal links up to `config["max_depth"]`.
    BFS or DFS, concurrency, obey_robots_txt, etc.

    Returns a dict: { "url": [list_of_internal_links], ... }
    """
    if config is None:
        config = dict(DEFAULT_SPIDER_CONFIG)
    if visited is None:
        visited = set()

    depth_limit = config["max_depth"]
    strategy = config["search_strategy"].lower()
    if strategy not in ["bfs", "dfs"]:
        strategy = "dfs"

    queue = [(url, 1)]  # store tuples of (url, current_depth)
    results = {}

    while queue:
        current_url, current_depth = (queue.pop() if strategy == "dfs" else queue.pop(0))

        if current_depth > depth_limit:
            _print_verbose(config, f"[DEBUG] Depth limit reached: {current_url}")
            continue

        if current_url in visited:
            continue
        visited.add(current_url)

        # robots.txt check
        if config["obey_robots_txt"] and robots_rules:
            if not is_allowed_by_robots(current_url, robots_rules):
                _print_verbose(config, f"[INFO] Skipping by robots.txt: {current_url}")
                continue

        # skip certain file extensions
        if any(current_url.lower().endswith(ext) for ext in config["skip_file_extensions"]):
            _print_verbose(config, f"[INFO] Skipping due to file extension: {current_url}")
            continue

        _print_verbose(config, f"[INFO] Spider scraping: {current_url} (depth={current_depth})")
        page_html = _fetch_page(current_url, config)
        if not page_html:
            continue

        # parse links
        dom = html.fromstring(page_html)
        extracted_urls = []
        parsed_base = urlparse(current_url)
        base_netloc = parsed_base.netloc

        for link in dom.xpath('//a[@href]'):
            href = link.get("href")
            if not href:
                continue
            full_link = urljoin(current_url, href)
            parsed_link = urlparse(full_link)

            if config["include_subdomains"]:
                # check root domain match
                if parsed_link.netloc.split('.')[-2:] != base_netloc.split('.')[-2:]:
                    continue
            else:
                if parsed_link.netloc != base_netloc:
                    continue

            extracted_urls.append(full_link)

        results[current_url] = extracted_urls
        next_depth = current_depth + 1

        # Prepare next-level expansions
        new_links = [(link, next_depth) for link in extracted_urls if link not in visited]

        if config["concurrency"] > 1 and next_depth <= depth_limit:
            # concurrency approach for immediate next layer
            with ThreadPoolExecutor(max_workers=config["concurrency"]) as executor:
                future_map = {}
                for link_url, d in new_links:
                    future_map[executor.submit(
                        spider_scrape_single,
                        link_url,
                        config,
                        visited,
                        robots_rules,
                        d
                    )] = link_url

                for future in as_completed(future_map):
                    single_result = future.result()
                    results.update(single_result)
        else:
            # no concurrency or depth limit reached
            queue.extend(new_links)

    return results

def spider_scrape_single(url: str, config: dict, visited: set, robots_rules: dict, depth: int) -> dict:
    """
    Helper function for single-level scraping in a concurrency scenario.
    Returns a dict: { url: [links] } just for the single page, no recursion.
    """
    local_results = {}
    if url in visited:
        return local_results
    visited.add(url)

    if config["obey_robots_txt"] and robots_rules:
        if not is_allowed_by_robots(url, robots_rules):
            _print_verbose(config, f"[INFO] Skipping by robots.txt: {url} (concurrent)")
            return local_results

    if any(url.lower().endswith(ext) for ext in config["skip_file_extensions"]):
        _print_verbose(config, f"[INFO] Skipping file extension: {url} (concurrent)")
        return local_results

    _print_verbose(config, f"[INFO][THREAD] Scraping single: {url} (depth={depth})")
    page_html = _fetch_page(url, config)
    if not page_html:
        return local_results

    dom = html.fromstring(page_html)
    extracted_urls = []
    parsed_base = urlparse(url)
    base_netloc = parsed_base.netloc

    for link in dom.xpath('//a[@href]'):
        href = link.get("href")
        if not href:
            continue
        full_link = urljoin(url, href)
        parsed_link = urlparse(full_link)

        if config["include_subdomains"]:
            if parsed_link.netloc.split('.')[-2:] != base_netloc.split('.')[-2:]:
                continue
        else:
            if parsed_link.netloc != base_netloc:
                continue

        extracted_urls.append(full_link)

    local_results[url] = extracted_urls
    return local_results

###############################################################################
# EXPORT FUNCTIONS
###############################################################################

def export_results_to_excel(results: dict, filename: str = "spider_results.xlsx"):
    """
    Exports the spider results to an Excel file using openpyxl.
    results dict format: { page_url: [list_of_links], ... }
    """
    if not OPENPYXL_AVAILABLE:
        print("[ERROR] openpyxl is not installed. Cannot export to Excel.")
        return

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "SpiderResults"

    # Header
    ws.append(["Source URL", "Extracted Link"])

    for page_url, links in results.items():
        if not links:
            ws.append([page_url, ""])
        else:
            for link in links:
                ws.append([page_url, link])

    wb.save(filename)
    print(f"[INFO] Results exported to Excel file: {filename}")

def export_results_to_sqlserver(
    results: dict,
    connection_string: str,
    table_name: str = "ScrapeResults",
    drop_if_exists: bool = False
):
    """
    Exports the spider results to a SQL Server table using pyodbc.
    `results` is a dict of { page_url: [link1, link2, ...], ... }.
    `connection_string` must be a valid ODBC connection string for SQL Server.

    Example connection_string:
      "DRIVER={ODBC Driver 17 for SQL Server};SERVER=localhost;DATABASE=MyDB;UID=user;PWD=pass"
    """
    if not PYODBC_AVAILABLE:
        print("[ERROR] pyodbc is not installed. Cannot export to SQL Server.")
        return

    try:
        with pyodbc.connect(connection_string) as conn:
            cursor = conn.cursor()

            # Optionally drop table if it exists
            if drop_if_exists:
                drop_sql = f"IF OBJECT_ID('{table_name}', 'U') IS NOT NULL DROP TABLE {table_name};"
                cursor.execute(drop_sql)
                conn.commit()

            # Create table if not exists
            create_table_sql = f"""
            IF OBJECT_ID('{table_name}', 'U') IS NULL
            BEGIN
                CREATE TABLE {table_name} (
                    Id INT IDENTITY(1,1) PRIMARY KEY,
                    SourceURL VARCHAR(1024),
                    ExtractedLink VARCHAR(1024)
                )
            END
            """
            cursor.execute(create_table_sql)
            conn.commit()

            # Insert data
            insert_sql = f"INSERT INTO {table_name} (SourceURL, ExtractedLink) VALUES (?, ?)"
            rows_to_insert = []
            for page_url, links in results.items():
                if not links:
                    rows_to_insert.append((page_url, None))
                else:
                    for link in links:
                        rows_to_insert.append((page_url, link))

            cursor.fast_executemany = True  # performance optimization
            cursor.executemany(insert_sql, rows_to_insert)
            conn.commit()

        print(f"[INFO] Results exported to SQL Server table: {table_name}")

    except Exception as e:
        print("[ERROR] SQL Server export failed:", e)

###############################################################################
# SCHEDULING
###############################################################################

class ScrapeScheduler:
    """
    Schedules scraping tasks at intervals or cron-based times with APScheduler.
    """
    def __init__(self):
        if not APSCHEDULER_AVAILABLE:
            print("[WARN] APScheduler not installed. Scheduling disabled.")
            self.scheduler = None
        else:
            self.scheduler = BackgroundScheduler()

    def start(self):
        if self.scheduler:
            self.scheduler.start()
            print("[INFO] ScrapeScheduler started.")
        else:
            print("[WARN] No scheduler available (APScheduler missing).")

    def stop(self):
        if self.scheduler:
            self.scheduler.shutdown()
            print("[INFO] ScrapeScheduler stopped.")

    def schedule_spider(self, url, config=None, run_interval_minutes=60):
        """
        Schedule repeated spider_scrape job at a set interval.
        """
        if not self.scheduler:
            print("[WARN] APScheduler not available.")
            return

        if not config:
            config = DEFAULT_SPIDER_CONFIG

        print(f"[INFO] Scheduling spider_scrape for {url} every {run_interval_minutes} mins.")

        def job_func():
            # If obeying robots, parse robots.txt
            robots_rules = None
            if config.get("obey_robots_txt"):
                txt = get_robots_txt(url, config)
                if txt:
                    robots_rules = parse_robots_txt(txt)

            # Run spider
            spider_scrape(url, config=config, visited=set(), robots_rules=robots_rules)

        self.scheduler.add_job(
            func=job_func,
            trigger='interval',
            minutes=run_interval_minutes
        )

    def schedule_custom_scrape(self, func, trigger_args: dict):
        """
        Schedule any custom function with a given APScheduler trigger.
        Example trigger_args: {'trigger': 'cron', 'hour': 2, 'minute': 30}
        """
        if not self.scheduler:
            print("[WARN] APScheduler not installed; can't schedule.")
            return
        self.scheduler.add_job(func=func, **trigger_args)

###############################################################################
# WORKFLOW MANAGER
###############################################################################

class WorkflowManager:
    """
    Manages saving/loading a set of scraping tasks (e.g. URL + config + schedule args)
    for future or repeated use. Stores to a local JSON file by default.

    Example usage:
        manager = WorkflowManager("workflows.json")
        manager.load_workflows()

        manager.add_workflow({
          "name": "ExampleCrawl",
          "url": "https://example.com",
          "config": { ... },
          "schedule_args": {"run_interval_minutes": 60}
        })

        manager.save_workflows()
    """
    def __init__(self, filepath="workflows.json"):
        self.filepath = filepath
        self.workflows = []

    def load_workflows(self):
        """Loads existing workflows from JSON file, if present."""
        if os.path.isfile(self.filepath):
            with open(self.filepath, "r", encoding="utf-8") as f:
                try:
                    data = json.load(f)
                    self.workflows = data.get("workflows", [])
                    print(f"[INFO] Loaded {len(self.workflows)} workflows from {self.filepath}")
                except json.JSONDecodeError:
                    print("[ERROR] Failed parsing JSON. Starting with empty workflows.")
                    self.workflows = []
        else:
            print(f"[INFO] No existing workflow file {self.filepath} found. Starting fresh.")

    def save_workflows(self):
        """Saves current workflows list to JSON file."""
        data = {"workflows": self.workflows}
        with open(self.filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        print(f"[INFO] Saved {len(self.workflows)} workflows to {self.filepath}")

    def add_workflow(self, workflow: dict):
        """
        Add a workflow. Example structure:
          {
            "name": "ExampleCrawl",
            "url": "https://example.com",
            "config": {...},
            "schedule_args": {"run_interval_minutes": 60}
          }
        """
        self.workflows.append(workflow)
        print(f"[INFO] Added workflow: {workflow.get('name', 'Unnamed')}")

    def get_workflows(self):
        """Returns the list of all workflows in memory."""
        return self.workflows

    def remove_workflow(self, name: str):
        """Remove a workflow by name."""
        before_count = len(self.workflows)
        self.workflows = [wf for wf in self.workflows if wf.get("name") != name]
        after_count = len(self.workflows)
        print(f"[INFO] Removed {before_count - after_count} workflows with name: {name}")

###############################################################################
# DEMO MAIN
###############################################################################

if __name__ == "__main__":
    # Minimal demonstration

    # 1) Basic config
    config = dict(DEFAULT_SPIDER_CONFIG)
    config["use_stealth"] = False
    config["max_depth"] = 2
    config["concurrency"] = 2
    config["obey_robots_txt"] = True
    config["include_subdomains"] = False
    config["verbose"] = True

    test_url = "https://example.com"

    # 2) robots.txt if obeying
    robots_rules = None
    if config["obey_robots_txt"]:
        txt = get_robots_txt(test_url, config)
        if txt:
            robots_rules = parse_robots_txt(txt)

    # 3) Spider
    results = spider_scrape(test_url, config=config, visited=set(), robots_rules=robots_rules)
    print("[INFO] Spider results:", results)

    # 4) Export to Excel (optional)
    export_results_to_excel(results, "example_spider_results.xlsx")

    # 5) Export to SQL Server (optional)
    # connection_string = "DRIVER={ODBC Driver 17 for SQL Server};SERVER=YOUR_SERVER;DATABASE=YOUR_DB;UID=USER;PWD=PASSWORD"
    # export_results_to_sqlserver(results, connection_string, table_name="SpiderResults", drop_if_exists=True)

    # 6) Scheduling example
    scheduler = ScrapeScheduler()
    scheduler.start()
    scheduler.schedule_spider(test_url, config=config, run_interval_minutes=1)

    # Let it run for 2 minutes
    try:
        time.sleep(120)
    finally:
        scheduler.stop()

    # 7) WorkflowManager usage
    manager = WorkflowManager("workflows.json")
    manager.load_workflows()
    manager.add_workflow({
        "name": "ExampleCrawl",
        "url": test_url,
        "config": config,
        "schedule_args": {"run_interval_minutes": 30}
    })
    manager.save_workflows()