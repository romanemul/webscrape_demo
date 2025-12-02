import re
from typing import Any
from abc import ABC, abstractmethod
import json
import xml
import xml.etree.ElementTree as ET
from decimal import Decimal, InvalidOperation

from lxml import etree, html
from bs4 import BeautifulSoup
import logging

logger = logging.getLogger(__name__)

class ParsingStrategy(ABC):
    @abstractmethod
    def extract_items(self, selectors: dict, raw_data: str) -> list:
        raise NotImplementedError

    @abstractmethod
    def extract_items_css(self, selectors):
        pass

class Parsing(ParsingStrategy):
    def __init__(self, data):
        self.data = data

    def extract_items(self, selectors: dict, raw_data: str) -> list:
        raise NotImplementedError


    def clean_price(self, text: Any) -> Decimal | None:
        if not text:
            return None

        if hasattr(text, 'get_text'):
            text = text.get_text(separator=' ', strip=False)

        if not text or not isinstance(text, str):
            return None

        text = text.replace('\xa0', ' ')

        match = re.search(r'''
            (?:^|[\s\-cenaodODCenaCena]+)   # buď začátek, nebo mezera, nebo slepené slovo
            ([\d\s.,]+)                     # samotné číslo s mezerami/tečkami/čárkami
            (?:\s*(?:Kč|,-|CZK|€|$|s?\s*DPH))?  # volitelný suffix
            ''', text, re.VERBOSE | re.IGNORECASE)

        if not match:
            return None

        raw = match.group(1)

        # Normalizace čísla
        cleaned = raw.replace(' ', '').replace('\u00a0', '')
        cleaned = cleaned.replace('.', '')
        if ',' in cleaned and not cleaned.endswith(','):
            cleaned = cleaned.replace(',', '.')

        cleaned = cleaned.rstrip('-.,')

        try:
            return Decimal(cleaned)
        except InvalidOperation:
            return None

    def extract_items_css(self, selectors):
        pass

class JSONParsingStrategy(Parsing):
    def __init__(self, raw_data):
        super().__init__(raw_data)

    def extract_items(self, selectors: dict, raw_data: str) -> list:
        parsed_data = json.loads(raw_data)

        return parsed_data

    def extract_items_css(self, selectors):
        data_to_parse = json.loads(self.data)

class XMLParsingStrategy(Parsing):
    def __init__(self, raw_data):
        super().__init__(raw_data)

    def extract_items(self, selectors, raw_data):
        # parsed_data = xml.loads(self.data)
        root = ET.fromstring(self.data)
        logger.info()

    def extract_items_css(self, selectors):
        pass


class CommentParsing:
    pass


class BeautifulSoupCommentParsingStrategy(CommentParsing):
    def __init__(self, raw_data):
        super().__init__(raw_data)

    def extract_items(self, selectors):
        pass

    def extract_items_css(self, selectors):
        body_txt = html.fromstring(self.raw_data)
        text = body_txt.cssselect(selectors['css_text'])

        text_content = []

        for comment in text:
            text_content.append(comment.text_content())

        text_content = ''.join(text_content)

        return text_content

class DocumentParsing:
    pass


class BeautifulSoupDocumentParsingStrategy(DocumentParsing):
    def __init__(self, raw_data):
        super().__init__(raw_data)

    def extract_items(self, selectors):
        pass

    def extract_items_css(self, selectors):
        body_txt = html.fromstring(self.data)
        text_css = body_txt.cssselect(selectors['css_text'])

        text_content = []

        for item in text_css:
            text_content.append(item.text_content())

        text_content = ''.join(text_content)

        return text_content

class BeautifulSoupParsingStrategy(Parsing):
    def __init__(self, raw_data):
        super().__init__(raw_data)
        self.soup = BeautifulSoup(raw_data, 'html.parser')

    def extract_items(self, selectors: dict, raw_data: str) -> list:
        soup = BeautifulSoup(raw_data, 'html5lib', from_encoding='utf-8').text

        items = self.soup.select('div.browsingitem')

        data = []

        for item in items:
            name_elem = item.select_one('a.name')
            price_elem = item.select_one('.price-box__primary-price__value')
            desc_elem = item.select_one('div.Description')
            domain = selectors['domain']

            name = name_elem.get_text(strip=True) if name_elem else None
            price = price_elem.get_text(strip=True) if price_elem else None
            description = desc_elem.get_text(strip=True) if desc_elem else None

            price = self.clean_price(price)

            data.append({
                "price": price,
                "item_name": name,
                "domain": domain,
                "description": description
            })

        return data

    def extract_text(self):
        self.data.extract_text()

    def extract_node_xpath(self, xpath_selector):
        dom = etree.HTML(str(self.data))
        xpath_selector = '/html/body'
        se = dom[0].xpath(xpath_selector)
        return  se

    def extract_items_selectors(self, selectors):
        soup = BeautifulSoup(self.data.page_source, 'html.parser')
        data = []

        items = soup.find_all('div', class_='imagebox')
        for item in items:
            item_name = item.find('div', class_="product-name").find('a')
            price = item.find('span', class_='sale')
            description = item.find('div', class_='category_sdesc')
            data.append((item_name, price, description))

        return data

    def extract_items_css(self, css_selectors):
        soup = BeautifulSoup(self.data, 'html.parser')

        data = []

        items = soup.select(css_selectors['css_table_items'])
        for item in items:
            item_name = item.select_one(css_selectors['css_item_name'])
            price = item.select_one(css_selectors['css_item_price'])
            description = item.select_one(css_selectors['css_item_description'])
            price = re.sub(r'\D', '', price.text)

            try:
                data.append((price, item_name.text, css_selectors['domain'], description.text))
            except:
                print('no item was added')

        return data


class ParsingStrategyDirector:
    @staticmethod
    def fallback(fallback_base_class, selectors, raw_data, depth=0):
        subclasses = fallback_base_class.__subclasses__()
        if not subclasses or depth >= len(subclasses):
            return []

        current_handler = subclasses[depth]

        try:
            result = current_handler(raw_data).extract_items(selectors, raw_data)
            if result is not None and result != []:
                print(f"[{current_handler.__name__}] → úspěšně extrahováno {len(result)} položek")
                return result

        except Exception as e:
            print(f"[{current_handler.__name__}] selhal: {e}")

        #další handler
        return ParsingStrategyDirector.fallback(fallback_base_class, selectors, raw_data, depth + 1)