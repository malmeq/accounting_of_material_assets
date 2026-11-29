import psycopg2
from psycopg2.extras import RealDictCursor
import os

class Database:
    def __init__(self, silent=False):
        self.config = {
            'host': os.getenv('DB_HOST', 'localhost'),
            'port': os.getenv('DB_PORT', '5432'),
            'database': os.getenv('DB_NAME', 'inventory_db'),
            'user': os.getenv('DB_USER', 'postgres'),
            'password': os.getenv('DB_PASSWORD', '0000')
        }
        self.connection = None
        self.silent = silent

    def connect(self):
        try:
            self.connection = psycopg2.connect(
                host=self.config['host'],
                port=self.config['port'],
                database=self.config['database'],
                user=self.config['user'],
                password=self.config['password'],
                cursor_factory=RealDictCursor
            )
            if not self.silent:
                print(f"Подключение к PostgreSQL установлено: {self.config['database']}@{self.config['host']}:{self.config['port']}")
            return True
        except Exception as e:
            print(f"Ошибка подключения к БД: {e}")
            return False
    # остальные методы без изменений
    
    def execute_query(self, query, params=None):
        if not self.connection:
            print("Нет подключения к БД")
            return None
            
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(query, params)
                if query.strip().upper().startswith('SELECT'):
                    result = cursor.fetchall()
                    return result
                else:
                    self.connection.commit()
                    rows_affected = cursor.rowcount
                    return rows_affected
        except Exception as e:
            self.connection.rollback()
            print(f"Ошибка выполнения запроса: {e}")
            print(f"Запрос: {query}")
            if params:
                print(f"Параметры: {params}")
            return None
    
    def close(self):
        if self.connection:
            self.connection.close()