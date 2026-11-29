import random
from datetime import datetime, timedelta
from database.connection import Database

class InventoryDataGenerator:
    def __init__(self):
        self.db = Database()

    def generate_initial_data(self):
        if not self.db.connect():
            return False

        try:
            categories = [
                "Канцелярские товары", "Хозяйственные товары", "Электроника",
                "Мебель", "Строительные материалы", "Сантехника"
            ]
            for cat in categories:
                self.db.execute_query(
                    "INSERT INTO categories (category_name) VALUES (%s) ON CONFLICT DO NOTHING",
                    (cat,)
                )

            cities = [
                "Москва", "Санкт-Петербург", "Новосибирск", "Екатеринбург", "Казань"
            ]
            for city in cities:
                self.db.execute_query(
                    "INSERT INTO cities (city_name) VALUES (%s) ON CONFLICT DO NOTHING",
                    (city,)
                )

            city_ids = self.db.execute_query("SELECT city_id, city_name FROM cities")
            city_map = {row['city_name']: row['city_id'] for row in city_ids}

            locations = [
                ("Центральный склад", "Москва"),
                ("Северный склад", "Санкт-Петербург"),
                ("Офис 1", "Москва"),
                ("Офис 2", "Новосибирск")
            ]
            for loc_name, city_name in locations:
                city_id = city_map.get(city_name, 1)
                self.db.execute_query(
                    "INSERT INTO locations (location_name, city_id) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                    (loc_name, city_id)
                )

            units = [
                ("штука", "шт"), ("килограмм", "кг"), ("метр", "м"),
                ("литр", "л"), ("упаковка", "уп")
            ]
            for name, short in units:
                self.db.execute_query(
                    "INSERT INTO units (unit_name, short_name) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                    (name, short)
                )

            categories_db = self.db.execute_query("SELECT category_id, category_name FROM categories")
            cat_map = {row['category_name']: row['category_id'] for row in categories_db}

            locations_db = self.db.execute_query("SELECT location_id, location_name FROM locations")
            loc_map = {row['location_name']: row['location_id'] for row in locations_db}

            units_db = self.db.execute_query("SELECT unit_id, unit_name FROM units")
            unit_map = {row['unit_name']: row['unit_id'] for row in units_db}

            today = datetime.now().date()
            items = [
                ("Ручка шариковая", "Канцелярские товары", "штука", "Центральный склад", 500, 10, 50, today + timedelta(days=365)),
                ("Бумага А4", "Канцелярские товары", "упаковка", "Центральный склад", 200, 5, 25, today + timedelta(days=180)),
                ("Моющее средство", "Хозяйственные товары", "литр", "Северный склад", 100, 8, 40, today + timedelta(days=120)),
                ("Клавиатура", "Электроника", "штука", "Офис 1", 30, 15, 80, None),
                ("Стул офисный", "Мебель", "штука", "Офис 2", 40, 20, 100, None),
                ("Монитор", "Электроника", "штука", "Офис 1", 15, 30, 150, None),
                ("Корректор", "Канцелярские товары", "штука", "Центральный склад", 120, 12, 60, today + timedelta(days=90)),
                ("Ведро", "Хозяйственные товары", "штука", "Северный склад", 50, 5, 25, today + timedelta(days=200)),
                ("Степлер", "Канцелярские товары", "штука", "Офис 2", 25, 8, 40, today + timedelta(days=150)),
                ("Лампа LED", "Электроника", "штука", "Офис 1", 80, 10, 50, today + timedelta(days=365))
            ]

            for name, cat_name, unit_name, loc_name, qty, price, min_stock, expiry in items:
                cat_id = cat_map.get(cat_name)
                unit_id = unit_map.get(unit_name)
                loc_id = loc_map.get(loc_name)
                if not cat_id or not unit_id:
                    continue
                self.db.execute_query("""
                    INSERT INTO items (name, category_id, unit_id, current_quantity, unit_price, min_stock, location_id, expiry_date)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """, (name, cat_id, unit_id, qty, price, min_stock, loc_id, expiry))

            print("Справочники и материальные ценности успешно загружены")
            return True
        except Exception as e:
            print(f"Ошибка при генерации начальных данных: {e}")
            return False
        finally:
            self.db.close()