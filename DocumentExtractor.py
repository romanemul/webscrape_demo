from bs4 import BeautifulSoup

class DocumentParsingStrategy:
    def __init__(self, selectors, data):

        self.data = data
        self.selectors = selectors

    def extract_text(self):
        pass

    def extract_text_css(self):
        soup = BeautifulSoup(self.data, 'html.parser')
        
        data = []
        
        item = soup.find_all(self.selectors['css_document_path'])
        doc = item.text()

        return doc