from database.connection import Database

def init_database():
    db = Database()
    if not db.connect():
        print("Не удалось подключиться к БД для инициализации")
        return False

    try:
        queries = [
            """
            CREATE TABLE IF NOT EXISTS categories (
                category_id SERIAL PRIMARY KEY,
                category_name VARCHAR(100) NOT NULL
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS cities (
                city_id SERIAL PRIMARY KEY,
                city_name VARCHAR(100) NOT NULL
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS locations (
                location_id SERIAL PRIMARY KEY,
                location_name VARCHAR(200) NOT NULL,
                city_id INTEGER REFERENCES cities(city_id)
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS units (
                unit_id SERIAL PRIMARY KEY,
                unit_name VARCHAR(20) NOT NULL UNIQUE,
                short_name VARCHAR(10)
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS items (
                item_id SERIAL PRIMARY KEY,
                name VARCHAR(255) NOT NULL,
                category_id INTEGER REFERENCES categories(category_id),
                unit_id INTEGER REFERENCES units(unit_id),
                current_quantity DECIMAL(12,2) NOT NULL DEFAULT 0,
                unit_price DECIMAL(12,2) DEFAULT 0,
                total_value DECIMAL(12,2) GENERATED ALWAYS AS (current_quantity * unit_price) STORED,
                location_id INTEGER REFERENCES locations(location_id),
                min_stock DECIMAL(12,2) DEFAULT 0,
                expiry_date DATE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS transactions (
                id SERIAL PRIMARY KEY,
                item_id INTEGER NOT NULL REFERENCES items(item_id) ON DELETE CASCADE,
                transaction_date TIMESTAMP NOT NULL DEFAULT NOW(),
                quantity DECIMAL(12,2) NOT NULL,
                transaction_type VARCHAR(20) NOT NULL,
                document_number VARCHAR(100),
                responsible_person VARCHAR(255),
                comment TEXT,
                created_at TIMESTAMP DEFAULT NOW()
            );
            """,
        ]
        for q in queries:
            db.execute_query(q)

        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_items_category ON items(category_id);",
            "CREATE INDEX IF NOT EXISTS idx_items_location ON items(location_id);",
            "CREATE INDEX IF NOT EXISTS idx_transactions_item ON transactions(item_id);",
            "CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(transaction_date);",
        ]
        for idx in indexes:
            db.execute_query(idx)

        # Если поле expiry_date уже существует (при обновлении), не добавлять
        db.execute_query("ALTER TABLE items ADD COLUMN IF NOT EXISTS expiry_date DATE;")

        print("База данных инициализирована")
        return True
    except Exception as e:
        print(f"Ошибка инициализации БД: {e}")
        return False
    finally:
        db.close()