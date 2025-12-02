import os
import mysql.connector as mysql
from typing import Optional, List, Dict, Any


class MySqlConnector:
    def __init__(self, connection_string=None):
        self.connection_string = connection_string
        self.mysql_connection = None

    def connect(self):
        if self.mysql_connection and self.mysql_connection.is_connected():
            return self

        if self.connection_string:
            params = dict(item.split('=') for item in self.connection_string.split(';') if '=' in item)
            self.mysql_connection = mysql.connect(
                user=params.get("User"),
                password=params.get("Password"),
                host=params.get("Server"),
                database=params.get("database")
            )
        else:
            self.mysql_connection = mysql.connect(
                user=os.getenv("MYSQL_LOGIN"),
                password=os.getenv("MYSQL_PASSWORD"),
                host=os.getenv("MYSQL_HOST"),
                database=os.getenv("MYSQL_DATABASE")
            )
        return self

    def close_connection(self):
        if self.mysql_connection and self.mysql_connection.is_connected():
            self.mysql_connection.close()

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close_connection()

    def get_site_settings(self, domain: str) -> Optional[Dict[str, Any]]:
        query = "SELECT * FROM site_selectors WHERE domain = %s"
        cursor = self.mysql_connection.cursor(dictionary=True)
        try:
            cursor.execute(query, (domain,))
            result = cursor.fetchall()

            if not result:
                return None

            return result[0]
        finally:
            cursor.close()

    def insert_items(self, data: List[Dict]):
        if not data:
            return

        cursor = self.mysql_connection.cursor()
        sql = "INSERT INTO items (price, item_name, domain, description) VALUES (%s, %s, %s, %s)"

        values = [
            (
                item.get('price'),
                (item.get('name') or item.get('item_name') or '').strip(),
                item.get('domain'),
                (item.get('description') or '').strip() or None
            )
            for item in data
        ]

        try:
            cursor.executemany(sql, values)
            self.mysql_connection.commit()
            print(f"Uloženo {len(data)} položek do DB.")
        except Exception as e:
            print(f"Chyba při insertu: {e}")
            self.mysql_connection.rollback()
        finally:
            cursor.close()

    def insert_document(self, url: str, html_content: str):
        cursor = self.mysql_connection.cursor()
        sql = "INSERT INTO documents (url, document) VALUES (%s, %s)"
        try:
            cursor.execute(sql, (url, html_content))
            self.mysql_connection.commit()
        finally:
            cursor.close()