import os
from dataclasses import dataclass

@dataclass
class DatabaseConfig:
    host: str = os.getenv('DB_HOST', 'localhost')
    port: str = os.getenv('DB_PORT', '5432')
    database: str = os.getenv('DB_NAME', 'inventory_db')
    user: str = os.getenv('DB_USER', 'postgres')
    password: str = os.getenv('DB_PASSWORD', '0000')

@dataclass
class AppConfig:
    initial_records: int = 500000
    weekly_records: int = 50000
    forecast_days: int = 7
    data_months: int = 12

app_config = AppConfig()
db_config = DatabaseConfig()