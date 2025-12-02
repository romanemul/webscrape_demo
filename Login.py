import os
from abc import ABC, abstractmethod
from dotenv import load_dotenv

load_dotenv()

class Login(ABC):
    def __init__(self):

        @abstractmethod
        def login():
            pass

        @abstractmethod
        def post():
            pass

        @abstractmethod
        def logout():
            pass

class NativeLogin(Login):
    def __init__(self, login_url, logout_url, token=None):
        super().__init__()

        self.token = token
        self.login = os.getenv("MYSQL_LOGIN")
        self.password = os.getenv("MYSQL_PASSWORD")
        self.login_url = login_url
        self.logout_url = logout_url

        def login():
            pass

        def logout():
            self.request_strategy.login.post(self.logout_url)

        def post():
            response = self.request_strategy.login.post(self.login_url)
            return response

class CloudscraperLogin(Login):
    def __init__(self, login_url, logout_url, token=None):
        super().__init__()

    def login(self):
        pass

    def post(self):
        pass

    def logout(self):
        pass
