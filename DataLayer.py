import mysql.connector
from abc import ABC, abstractmethod

class Connections(ABC):
    def __init__(self):
        @abstractmethod
        def read():
            pass

        @abstractmethod
        def update():
            pass

        @abstractmethod
        def insert():
            pass

class SettingsReader(Connections):
    def __init__(self, table_name, connection_string=None):
        super().__init__()
        self.table_name = table_name

        def Read():
            mydb = mysql.connector.connect(
                host="localhost",
                user="settings",
                password="settings",
                port=3306
            )

            conn = mydb.connect("select * from %1", self.table_name)

class AWSReader(Connections):
    def __init__(self):
        super().__init__()

    def Read(self):
        pass
