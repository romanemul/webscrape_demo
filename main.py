import argparse
import logging
import sys
from enum import Enum
from urllib.parse import urlparse
from typing import Optional, Dict
import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from ApplicationServer import MySqlConnector
from ParsingStrategy import ParsingStrategyDirector, Parsing
from RequestStrategy import RequestStrategyDirector


logger = logging.getLogger(__name__)

class ExtractorType(Enum):
    COMMERCE = 0
    DOCUMENT = 1
    COMMENT = 2

app = FastAPI(title="Scraping Framework", version="2.0")

class ScrapeRequest(BaseModel):
    url: str

@app.post("/scrape")
async def api_scrape(payload: ScrapeRequest):
    return run_scrape(payload.url)

@app.get("/health")
async def health():
    return {"status": "ready", "mode": "web"}

def run_scrape(url: str) -> dict:
    domain = urlparse(url).hostname
    logger.info(f"Scrapuji: {url} (doména: {domain})")

    selectors = {}

    selectors['domain'] = 'www.alza.cz'

    logger.info(f"Načteno {len(selectors)} selektorů")

    html = RequestStrategyDirector.fallback(
        url=url,
        selectors=selectors
    )

    if not html:
        raise ValueError("Všechny request strategie selhaly")

    logger.info(f"Úspěšně získán HTML ({len(html)} znaků)")

    parsed_data = ParsingStrategyDirector.fallback(Parsing, selectors, html)

    if not parsed_data:
        logger.warning("Nepodařilo se parsovat žádná data (nebo je stránka prázdná)")

    return {
        "url": url,
        "domain": domain,
        "selectors_used": list(selectors.keys()),
        "html_length": len(html),
        "items_count": len(parsed_data) if parsed_data else 0,
        "status": "success"
    }


def cli_mode():
    print("Scraping Framework – CLI mód")
    print("Zadejte URL (nebo 'exit' pro ukončení):")

    while True:
        url = input("\nURL: ").strip()
        if url.lower() in ["exit", "quit", "konec"]:
            print("Nashledanou!")
            break
        if not url.startswith(("http://", "https://")):
            print("Chyba: Zadejte platnou URL s http/https")
            continue

        try:
            result = run_scrape(url)
            print(f"\nÚSPĚCH! Načteno {result['html_length']} znaků")
            print(f"Doména: {result['domain']}")
            print(f"Použité selektory: {list(result['selectors_used'].keys())}")
        except Exception as e:
            print(f"SELHALO: {e}")


def single_mode(url: str):
    try:
        result = run_scrape(url)
        print("ÚSPĚCH!")
        print(f"URL: {result['url']}")
        print(f"HTML délka: {result['html_length']}")
    except Exception as e:
        print(f"SELHALO: {e}")
        sys.exit(1)

#adding modes
def create_parser():
    parser = argparse.ArgumentParser(description="Scraping Framework – více režimů")
    subparsers = parser.add_subparsers(dest="mode", help="Režim spuštění")

    # Web API
    web = subparsers.add_parser("web", help="Spustí FastAPI server")
    web.add_argument("--host", default="localhost", help="Default: localhost")
    web.add_argument("--port", type=int, default=8002, help="Default: 8002")

    # CLI interactive
    subparsers.add_parser("cli", help="Interaktivní příkazová řádka")

    # Single URL
    single = subparsers.add_parser("single", help="Scrapne jednu URL a skončí")
    single.add_argument("url", help="URL k načtení")

    return parser

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)


def main():
    parser = create_parser()
    args = parser.parse_args()

    if not args.mode:
        parser.print_help()
        sys.exit(1)

    if args.mode == "web":
        logger.info(f"Spouštím WEB API na http://{args.host}:{args.port}")
        uvicorn.run("main:app", host=args.host, port=args.port, reload=True)

    elif args.mode == "cli":
        cli_mode()

    elif args.mode == "single":
        single_mode(args.url)

    else:
        print(f"Neznámý mód: {args.mode}")
        parser.print_help()

if __name__ == "__main__":
    main()