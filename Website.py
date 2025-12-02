class WebSite():
    def __init__(self, url, settings):
        self.url = url
        self.settings = settings
        self.top_level = settings.top_level