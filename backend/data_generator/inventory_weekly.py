import random
from datetime import datetime, timedelta
from database.connection import Database

class WeeklyInventoryGenerator:
    def __init__(self):
        self.db = Database()

    def generate_weekly_movements(self):
        if not self.db.connect():
            return False

        try:
            items = self.db.execute_query("SELECT item_id, current_quantity, min_stock FROM items")
            if not items:
                print("Нет данных о материальных ценностях. Запустите --init сначала.")
                return False

            last_date_result = self.db.execute_query("SELECT MAX(transaction_date) as last_date FROM transactions")
            last_date = last_date_result[0]['last_date'] if last_date_result[0]['last_date'] else datetime.now() - timedelta(days=7)
            start_date = last_date + timedelta(days=1)
            end_date = start_date + timedelta(days=7)

            for item in items:
                item_id = item['item_id']
                current_qty = float(item['current_quantity'])
                min_stock = float(item['min_stock']) if item['min_stock'] else 0

                for day in range(7):
                    trans_date = start_date + timedelta(days=day)
                    if random.random() < 0.6:
                        max_consumption = max(1, int(current_qty * 0.1)) if current_qty > 0 else 0
                        if max_consumption > 0:
                            consumption = random.randint(1, min(max_consumption, 50))
                            self.db.execute_query("""
                                INSERT INTO transactions (item_id, transaction_date, quantity, transaction_type, comment)
                                VALUES (%s, %s, %s, 'expense', 'Расход по недельной операции')
                            """, (item_id, trans_date, -consumption))
                            current_qty -= consumption

                if min_stock > 0 and current_qty < min_stock:
                    replenishment = random.randint(int(min_stock * 1.2), int(min_stock * 2))
                    self.db.execute_query("""
                        INSERT INTO transactions (item_id, transaction_date, quantity, transaction_type, comment)
                        VALUES (%s, %s, %s, 'receipt', 'Автоматическое пополнение запаса')
                    """, (item_id, end_date, replenishment))
                    current_qty += replenishment

                self.db.execute_query("""
                    UPDATE items SET current_quantity = %s WHERE item_id = %s
                """, (current_qty, item_id))

            print(f"Сгенерированы движения за период с {start_date.date()} по {end_date.date()}")
            return True
        except Exception as e:
            print(f"Ошибка при генерации недельных движений: {e}")
            return False
        finally:
            self.db.close()