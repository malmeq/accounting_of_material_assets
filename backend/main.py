import argparse
import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config.settings import app_config, db_config
from database.connection import Database

def main():
    parser = argparse.ArgumentParser(description='Система учёта материальных ценностей')
    
    parser.add_argument('--setup', action='store_true', help='Создание структуры БД')
    parser.add_argument('--init', action='store_true', help='Первоначальная загрузка тестовых данных')
    parser.add_argument('--weekly', action='store_true', help='Еженедельная генерация движений')
    parser.add_argument('--status', action='store_true', help='Статус системы')
    parser.add_argument('--reset', action='store_true', help='ОПАСНО: полный сброс всех данных')
    
    args = parser.parse_args()
    
    if args.setup:
        print("Настройка структуры базы данных...")
        from scripts.init_database import init_database
        init_database()
    
    elif args.init:
        print("Первоначальная загрузка тестовых данных...")
        db = Database(silent=True)
        if db.connect():
            result = db.execute_query("SELECT COUNT(*) as count FROM items;")
            if result and result[0]['count'] > 0:
                print("В базе уже есть данные! Используйте --weekly для добавления новых данных.")
                print("Если хотите начать заново, используйте --reset (ОПАСНО: удалит все данные!)")
                db.close()
                return
            db.close()
        else:
            print("Не удалось подключиться к БД. Проверьте настройки.")
            return
        
        from data_generator.inventory_init import InventoryDataGenerator
        generator = InventoryDataGenerator()
        generator.generate_initial_data()
    
    elif args.weekly:
        print("Еженедельное добавление тестовых движений...")
        from data_generator.inventory_weekly import WeeklyInventoryGenerator
        generator = WeeklyInventoryGenerator()
        generator.generate_weekly_movements()
    
    elif args.status:
        check_system_status()
    
    elif args.reset:
        reset_database()
    
    else:
        print("""
Система учёта материальных ценностей

  --setup     - Создать структуру БД (таблицы, индексы)
  --init      - Загрузить тестовые данные (справочники, МЦ, остатки)
  --weekly    - Еженедельное добавление тестовых движений (приход/расход)
  --status    - Показать статус системы
  --reset     - Полный сброс всех данных (УДАЛИТ ВСЁ!)
        """)

def reset_database():
    confirm = input("ВНИМАНИЕ: Это удалит ВСЕ данные! Продолжить? (y/n): ")
    if confirm.lower() != 'y':
        print("Отменено")
        return
    
    db = Database()
    if db.connect():
        try:
            db.execute_query("DROP TABLE IF EXISTS transactions CASCADE;")
            db.execute_query("DROP TABLE IF EXISTS items CASCADE;")
            db.execute_query("DROP TABLE IF EXISTS locations CASCADE;")
            db.execute_query("DROP TABLE IF EXISTS units CASCADE;")
            db.execute_query("DROP TABLE IF EXISTS categories CASCADE;")
            db.execute_query("DROP TABLE IF EXISTS cities CASCADE;")
            print("Все таблицы удалены")
        except Exception as e:
            print(f"Ошибка при сбросе: {e}")
        finally:
            db.close()

def check_system_status():
    db = Database()
    if not db.connect():
        print("Не удалось подключиться к БД")
        return
    
    try:
        print("СТАТУС СИСТЕМЫ УЧЁТА МАТЕРИАЛЬНЫХ ЦЕННОСТЕЙ")
        
        result = db.execute_query("SELECT COUNT(*) as count FROM items;")
        items_count = result[0]['count'] if result else 0
        print(f"  Всего наименований МЦ: {items_count}")
        
        result = db.execute_query("SELECT SUM(total_value) as total_value FROM items;")
        total_value = result[0]['total_value'] if result and result[0]['total_value'] else 0
        print(f"  Суммарная стоимость: {total_value:.2f} руб.")
        
        result = db.execute_query("SELECT COUNT(*) as count FROM items WHERE current_quantity < min_stock AND min_stock > 0;")
        low_stock = result[0]['count'] if result else 0
        print(f"  Позиций с остатком ниже минимума: {low_stock}")
        
        result = db.execute_query("SELECT COUNT(*) as count FROM transactions;")
        trans_count = result[0]['count'] if result else 0
        print(f"  Всего операций (движений): {trans_count}")
        
        result = db.execute_query("SELECT MIN(transaction_date) as min_date, MAX(transaction_date) as max_date FROM transactions;")
        if result and result[0]['min_date']:
            print(f"  Период движений: {result[0]['min_date']} - {result[0]['max_date']}")
        
        if items_count == 0:
            print("Рекомендация: Запустите --setup и --init для первоначальной настройки")
        elif low_stock > 0:
            print(f"Рекомендация: {low_stock} позиций требуют пополнения.")
        else:
            print("Система готова к работе.")
    except Exception as e:
        print(f"Ошибка при проверке статуса: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    main()