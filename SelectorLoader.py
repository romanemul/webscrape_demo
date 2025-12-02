from bs4 import BeautifulSoup

from RequestStrategy import RequestStrategy
from main import ScrapeRequest


class SelectorLoader:
    def __init__(self, db):
        self.db = db

    async def load(self, request: ScrapeRequest):
        result = await self.db.get_selectors_for_url(request.url)

        if result:
            return result

        # Pokud nejsou v DB → použij autoselector
        auto = AutoSelector()
        return auto.generate(request.html or await fetch_html(request.url))

class HtmlFetcher:
    def __init__(self, strategy: RequestStrategy):
        self.strategy = strategy

    async def fetch(self, url):
        return await self.strategy.get(url)

class HtmlParser:
    def parse(self, html, selectors):
        soup = BeautifulSoup(html, "html.parser")
        result = {}
        for key, sel in selectors.items():
            result[key] = soup.select_one(sel).get_text(strip=True) if soup.select_one(sel) else None
        return result