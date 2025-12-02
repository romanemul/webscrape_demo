from abc import ABC ,abstractmethod
from typing import Optional

import cloudscraper
import requests
from selenium import webdriver
from selenium.webdriver.chrome.webdriver import WebDriver
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from selenium.webdriver.edge.options import Options as EdgeOptions
from selenium import webdriver
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from selenium.common.exceptions import TimeoutException, WebDriverException

from enum import Enum

from selenium.webdriver.support.wait import WebDriverWait
from Login import Login

from playwright.sync_api import sync_playwright
from playwright_stealth import stealth_sync
import time
import logging

logger = logging.getLogger(__name__)

class RequestStrategyPriority(Enum):
    REQUEST = 0
    SELENIUM = 1
    CLOUDSCRAPER = 4

class RequestHandler:
    def __init__(self, next_handler=None):
        self.next_handler = next_handler

    def handle(self, url, selectors):
        raise NotImplementedError("Handler must implement 'handle'")


class RequestStrategy(ABC):
    def __init__(self):
        self.headers = None
        self.login = Login()

    @abstractmethod
    def get(self, url, selectors):
        pass

    def get_headers(self):
        return {'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/51.0.2704.103 Safari/537.36'}

    @abstractmethod
    def set_headers(self, headers):
        self.headers = headers

    @abstractmethod
    def next_strategy(self):
        pass

    @abstractmethod
    def login(self):
        pass


class RequestsRequestStrategy(RequestStrategy):

    def __init__(self):
        super().__init__()

    def get(self, url: str, selectors: dict | None = None) -> Optional[str]:

        try:
            headers = self.get_headers()
            logger.info(f"[Requests] Stahuji → {url}")

            response = requests.get(
                url=url,
                headers=headers,
                timeout=15,
                allow_redirects=True,
                verify=True
            )

            if response.status_code == 200:
                html = response.text
                if len(html.strip()) > 100:
                    logger.info(f"[Requests] ÚSPĚCH – {len(html)} znaků")
                    return html
                else:
                    logger.warning("[Requests] HTML je příliš krátké (možná chyba stránky)")
            else:
                logger.warning(f"[Requests] HTTP {response.status_code}")

        except requests.exceptions.Timeout:
            logger.warning("[Requests] Timeout po 15s")
        except requests.exceptions.ConnectionError:
            logger.warning("[Requests] Nelze se připojit (DNS, síť)")
        except requests.exceptions.RequestException as e:
            logger.warning(f"[Requests] Jiná chyba: {e}")

        return None


class CloudscraperRequestStrategy(RequestStrategy):
    def __init__(self):
        super().__init__()

    def handle(self, url, selectors):
        self.get(url, selectors)

    def get(self, url, selectors):
        scraper = cloudscraper.create_scraper()
        headers = self.get_headers()
        response = scraper.get(url, headers=headers, timeout=10)

        if response.status_code != 200:
            self.handle(url, selectors)
            return

        return response.text

    def set_headers(self, headers):
        pass

    def next_strategy(self):
        self.next_strategy()

    def login(self):
        return self.login.login()


class SeleniumStrategy(RequestStrategy, RequestHandler):
    def __init__(self, headless: bool = True, window_size: str = "1920,1080"):
        super().__init__()
        self.headless = headless
        self.window_size = window_size
        self.driver: WebDriver | None = None
        self.wait = None

    def _setup_driver(self) -> WebDriver:
        raise NotImplementedError("Podtřída musí implementovat _setup_driver()")

    def __enter__(self):
        self.driver = self._setup_driver()
        self.wait = WebDriverWait(self.driver, 20)
        self.driver.set_window_size(*map(int, self.window_size.split(',')))
        self.driver.implicitly_wait(10)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Automatické zavření driveru"""
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass
            self.driver = None

    def handle(self, url, selectors):
        return self.get(url, selectors)

    def get(self, url: str, selectors: dict | None = None) -> str | None:
        selectors = selectors or {}
        try:
            with self:
                self.driver.get(url)
                time.sleep(3)

                if selectors.get('css_accept_cookies_button'):
                    self._accept_cookies(selectors['css_accept_cookies_button'])

                wait_selector = selectors.get('css_product_container') or 'body'

                try:
                    self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, wait_selector)))
                except TimeoutException:
                    logger.warning(f"Timeout při čekání na selektor: {wait_selector}")

                # Scroll pro načtení lazy-load obsahu
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight / 2);")
                time.sleep(2)
                self.driver.execute_script("window.scrollTo(0, 0);")

                return self.driver.page_source

        except WebDriverException as e:
            logger.error(f"Selenium chyba na {url}: {e}")
            return None
        except Exception as e:
            logger.error(f"Neočekávaná chyba v SeleniumStrategy: {e}")
            return None

    def _accept_cookies(self, button_selector: str):

        try:
            button = self.wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, button_selector))
            )
            button.click()
            logger.info("Cookies přijaty")
            time.sleep(1)
        except TimeoutException:
            logger.debug("Tlačítko cookies nenalezeno nebo už zmizelo")
        except Exception as e:
            logger.warning(f"Chyba při klikání na cookies: {e}")

    def get_headers(self):
        return {'User-Agent': 'Mozilla/5.0 (Selenium)'}

    def set_headers(self, headers):
        pass

    def next_strategy(self):
        pass

    def login(self):
        pass

    def get_status_code(self):
        try:
            return self.driver.execute_script("""
                var perf = window.performance.getEntriesByType("navigation")[0];
                return perf ? perf.responseStatus || 200 : 200;
            """)
        except:
            return 200


class SeleniumFirefoxRequestStrategy(SeleniumStrategy):
    def __init__(self, headless=False):
        super().__init__()

        self.options = FirefoxOptions()

        if headless is True:
            self.options.add_argument("--headless")

    def handle(self, url, selectors):
        self.get(url, selectors)

    def login(self):
        pass

    @staticmethod
    def click_button(self, driver, selectors):
        wait = WebDriverWait(driver, 10)
        button = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, selectors['css_accept_cookies_button'])))

        button.click()

    def get(self, url, selectors=None):
        response_code = self.get_status_code()

        driver = webdriver.Firefox(options=self.options)
        headers = {"User-Agent": "Mozilla/5.0"}

        try:
            driver.get(url)
            html = driver.page_source
            return html
        finally:
            driver.quit()

        driver.get(url)
        cookies = driver.get_cookies()

        if selectors['css_accept_cookies_button'] != None:
            self.click_button(driver, selectors)
            driver.refresh()

        return self
        # return driver, cookies


class SeleniumChromeRequestStrategy(SeleniumStrategy):
    def __init__(self, headless: bool = True):
        super().__init__(headless=headless)

    def _setup_driver(self) -> WebDriver:
        from selenium.webdriver.chrome.options import Options
        options = Options()
        if self.headless:
            options.add_argument("--headless=new")  # nový headless mód (lepší)
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            options.add_argument("--disable-gpu")
            options.add_argument("--window-size=1920,1080")

        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)

        return webdriver.Chrome(options=options)


class SeleniumEdgeRequestStrategy(SeleniumStrategy):
    def __init__(self, headless=False):
        super().__init__()

        self.options = EdgeOptions()

        if headless:
            self.options.add_argument("--headless")

    def login(self):
        pass

    def get(self, url, selectors=None):
        driver = webdriver.Edge(options=self.options)
        driver.get(url)
        return driver

class PlaywrightStealthStrategy(RequestStrategy, RequestHandler):
    def __init__(self, headless: bool = True):
        super().__init__()
        self.headless = headless
        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None

    def __enter__(self):
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch(headless=self.headless)
        self.context = self.set_headers()
        self.page = self.context.new_page()
        stealth_sync(self.page)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.browser:
            self.browser.close()
        if self.playwright:
            self.playwright.stop()

    def handle(self, url, selectors):
        return self.get(url, selectors)

    def get(self, url, selectors=None):
        selectors = selectors or {}
        wait_selector = selectors.get('css_product_container') or 'body'

        try:
            with self:
                self.page.goto(url, timeout=30000, wait_until='domcontentloaded')

                try:
                    self.page.wait_for_selector(wait_selector, timeout=25000)
                except:
                    self.page.wait_for_load_state('networkidle', timeout=20000)

                time.sleep(2)

                html = self.page.content()
                if len(html) > 1000:
                    logger.info(f"PlaywrightStealthStrategy probehlo uspesne {url}")
                    return html
                else:
                    logger.warning("Playwright vrátil příliš krátký HTML")
                    return None

        except Exception as e:
            logger.error(f"PlaywrightStealthStrategy selhala: {e}")
            return None

    def set_headers(self):
        headers = {
        'viewport':{'width': 1920, 'height': 1080},
        'user_agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64)...',
        'locale':'cs-CZ',
        'timezone_id':'Europe/Prague'}
        return headers

    def next_strategy(self):
        pass

    def login(self):
        pass


class RequestStrategyDirector:
    @staticmethod
    def fallback(url: str, selectors: dict | None = None, depth=0) -> str | None:
        subclasses = RequestStrategy.__subclasses__()
        if not subclasses or depth >= len(subclasses):
            return []

        for i, StrategyClass in enumerate(subclasses):
            strategy_name = StrategyClass.__name__
            instance = None
            try:
                logger.info(f"[{i + 1}/{len(subclasses)}] Zkouším → {strategy_name}")
                instance = StrategyClass()
                html = instance.get(url, selectors or {})

                if isinstance(html, str) and len(html.strip()) > 300:
                    logger.info(f"ÚSPĚCH přes {strategy_name}")
                    return html

                logger.warning(f"{strategy_name} vrátil prázdný výsledek")

            except Exception as e:
                logger.warning(f"{strategy_name} selhal: {e}")

            finally:
                if hasattr(instance, 'driver') and instance and getattr(instance, 'driver', None):
                    try:
                        instance.driver.quit()
                    except:
                        pass

        logger.error("VŠECHNY request strategie selhaly")
        return None