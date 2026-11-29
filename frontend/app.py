import os
import sys
import threading
from flask import Flask, render_template, jsonify, request, redirect, session, url_for, flash
from datetime import datetime, date
import hashlib
import secrets

sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))

app = Flask(__name__)
app.config['SECRET_KEY'] = 'inventory-secret-key-2024'

DEFAULT_USERS = {
    'admin': 'admin123',
    'analyst': 'analyst123'
}

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

HASHED_USERS = {user: hash_password(password) for user, password in DEFAULT_USERS.items()}

def check_auth(username, password):
    if username in HASHED_USERS:
        return hash_password(password) == HASHED_USERS[username]
    return False

def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('logged_in'):
            flash('Пожалуйста, войдите в систему', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

class DatabaseManager:
    def __init__(self):
        self.backend_available = False
        self.last_update_time = None
        self._check_backend_availability()

    def _check_backend_availability(self):
        try:
            from database.connection import Database
            test_db = Database()
            if test_db.connect():
                test_db.close()
                self.backend_available = True
        except:
            pass

    def get_items(self, category_id=None, location_id=None, search=None, limit=100, offset=0):
        try:
            from database.connection import Database
            db = Database()
            if not db.connect():
                return {'items': [], 'total_count': 0}
            base_query = """
                SELECT i.item_id, i.name, i.current_quantity, i.unit_price, i.total_value,
                       i.location_id, l.location_name, c.category_name, u.unit_name,
                       i.min_stock, i.unit_id, i.expiry_date
                FROM items i
                LEFT JOIN locations l ON i.location_id = l.location_id
                LEFT JOIN categories c ON i.category_id = c.category_id
                LEFT JOIN units u ON i.unit_id = u.unit_id
                WHERE 1=1
            """
            params = []
            if category_id:
                base_query += " AND i.category_id = %s"
                params.append(int(category_id))
            if location_id:
                base_query += " AND i.location_id = %s"
                params.append(int(location_id))
            if search:
                base_query += " AND i.name ILIKE %s"
                params.append(f"%{search}%")
            count_query = f"SELECT COUNT(*) as total FROM ({base_query}) as filtered"
            count_result = db.execute_query(count_query, params)
            total_count = count_result[0]['total'] if count_result else 0
            paginated_query = base_query + " ORDER BY i.name LIMIT %s OFFSET %s"
            params.extend([limit, offset])
            result = db.execute_query(paginated_query, params)
            db.close()
            return {'items': result if result else [], 'total_count': total_count}
        except Exception as e:
            print(f"Ошибка в get_items: {e}")
            return {'items': [], 'total_count': 0}

    def get_item_by_id(self, item_id):
        try:
            from database.connection import Database
            db = Database()
            if not db.connect():
                return None
            result = db.execute_query("""
                SELECT i.*, c.category_name, l.location_name, u.unit_name
                FROM items i
                LEFT JOIN categories c ON i.category_id = c.category_id
                LEFT JOIN locations l ON i.location_id = l.location_id
                LEFT JOIN units u ON i.unit_id = u.unit_id
                WHERE i.item_id = %s
            """, (item_id,))
            db.close()
            return result[0] if result else None
        except:
            return None

    def create_item(self, name, category_id, unit_id, current_quantity, unit_price, min_stock, location_id, expiry_date):
        try:
            from database.connection import Database
            db = Database()
            if not db.connect():
                return False
            db.execute_query("""
                INSERT INTO items (name, category_id, unit_id, current_quantity, unit_price, min_stock, location_id, expiry_date)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (name, category_id, unit_id, current_quantity, unit_price, min_stock, location_id, expiry_date))
            db.close()
            return True
        except Exception as e:
            print(f"Ошибка create_item: {e}")
            return False

    def update_item(self, item_id, name, category_id, unit_id, current_quantity, unit_price, min_stock, location_id, expiry_date):
        try:
            from database.connection import Database
            db = Database()
            if not db.connect():
                return False
            db.execute_query("""
                UPDATE items
                SET name=%s, category_id=%s, unit_id=%s, current_quantity=%s, unit_price=%s, min_stock=%s, location_id=%s, expiry_date=%s
                WHERE item_id=%s
            """, (name, category_id, unit_id, current_quantity, unit_price, min_stock, location_id, expiry_date, item_id))
            db.close()
            return True
        except Exception as e:
            print(f"Ошибка update_item: {e}")
            return False

    def delete_item(self, item_id):
        try:
            from database.connection import Database
            db = Database()
            if not db.connect():
                return False
            db.execute_query("DELETE FROM items WHERE item_id=%s", (item_id,))
            db.close()
            return True
        except:
            return False

    def get_transactions(self, item_id=None, start_date=None, end_date=None, trans_type=None, limit=100, offset=0):
        # без изменений (опускаю для краткости)
        try:
            from database.connection import Database
            db = Database()
            if not db.connect():
                return {'transactions': [], 'total_count': 0}
            base_query = """
                SELECT t.id, t.item_id, i.name as item_name, t.transaction_date, t.quantity,
                       t.transaction_type, t.document_number, t.responsible_person, t.comment
                FROM transactions t
                LEFT JOIN items i ON t.item_id = i.item_id
                WHERE 1=1
            """
            params = []
            if item_id:
                base_query += " AND t.item_id = %s"
                params.append(int(item_id))
            if start_date:
                base_query += " AND t.transaction_date >= %s"
                params.append(start_date)
            if end_date:
                base_query += " AND t.transaction_date <= %s"
                params.append(end_date)
            if trans_type:
                base_query += " AND t.transaction_type = %s"
                params.append(trans_type)
            count_query = f"SELECT COUNT(*) as total FROM ({base_query}) as filtered"
            count_result = db.execute_query(count_query, params)
            total_count = count_result[0]['total'] if count_result else 0
            paginated_query = base_query + " ORDER BY t.transaction_date DESC LIMIT %s OFFSET %s"
            params.extend([limit, offset])
            result = db.execute_query(paginated_query, params)
            db.close()
            return {'transactions': result if result else [], 'total_count': total_count}
        except Exception as e:
            print(f"Ошибка in get_transactions: {e}")
            return {'transactions': [], 'total_count': 0}

    def add_transaction(self, item_id, quantity, transaction_type, document_number='', responsible_person='', comment=''):
        # без изменений
        try:
            from database.connection import Database
            db = Database()
            if not db.connect():
                return False
            if transaction_type == 'expense' and quantity > 0:
                item = db.execute_query("SELECT current_quantity FROM items WHERE item_id=%s", (item_id,))
                if item and item[0]['current_quantity'] < quantity:
                    db.close()
                    return False
            qty = -quantity if transaction_type == 'expense' else quantity
            db.execute_query("""
                INSERT INTO transactions (item_id, transaction_date, quantity, transaction_type, document_number, responsible_person, comment)
                VALUES (%s, NOW(), %s, %s, %s, %s, %s)
            """, (item_id, qty, transaction_type, document_number, responsible_person, comment))
            update_qty = -quantity if transaction_type == 'expense' else quantity
            db.execute_query("""
                UPDATE items SET current_quantity = current_quantity + %s
                WHERE item_id = %s
            """, (update_qty, item_id))
            db.close()
            return True
        except Exception as e:
            print(f"Ошибка add_transaction: {e}")
            return False

    def get_stats(self):
        try:
            from database.connection import Database
            db = Database()
            if not db.connect():
                return {}
            stats = {}
            stats['total_items'] = db.execute_query("SELECT COUNT(*) as count FROM items")[0]['count']
            stats['total_value'] = db.execute_query("SELECT SUM(total_value) as total FROM items")[0]['total'] or 0
            stats['low_stock'] = db.execute_query("SELECT COUNT(*) as count FROM items WHERE current_quantity < min_stock AND min_stock > 0")[0]['count']
            # Количество просроченных
            stats['expired_items'] = db.execute_query("SELECT COUNT(*) as count FROM items WHERE expiry_date < CURRENT_DATE AND expiry_date IS NOT NULL")[0]['count']
            db.close()
            return stats
        except Exception as e:
            print(f"Ошибка get_stats: {e}")
            return {}

    def get_categories(self):
        # без изменений
        try:
            from database.connection import Database
            db = Database()
            if not db.connect():
                return []
            result = db.execute_query("SELECT category_id, category_name FROM categories ORDER BY category_name")
            db.close()
            return result
        except:
            return []

    def get_locations(self):
        # без изменений
        try:
            from database.connection import Database
            db = Database()
            if not db.connect():
                return []
            result = db.execute_query("SELECT location_id, location_name FROM locations ORDER BY location_name")
            db.close()
            return result
        except:
            return []

    def get_units(self):
        # без изменений
        try:
            from database.connection import Database
            db = Database()
            if not db.connect():
                return []
            result = db.execute_query("SELECT unit_id, unit_name FROM units ORDER BY unit_name")
            db.close()
            return result
        except:
            return []

    def get_alerts(self):
        # без изменений
        try:
            from database.connection import Database
            db = Database()
            if not db.connect():
                return []
            alerts = db.execute_query("""
                SELECT item_id, name, current_quantity, min_stock
                FROM items
                WHERE current_quantity < min_stock AND min_stock > 0
                ORDER BY (current_quantity / min_stock) ASC
            """)
            db.close()
            return alerts
        except:
            return []

db_manager = DatabaseManager()

# Маршруты (оставляем без изменений, но обновляем создание/редактирование)
@app.route('/')
@login_required
def dashboard():
    return render_template('dashboard.html', username=session.get('username'), role=session.get('role'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if session.get('logged_in'):
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        if check_auth(username, password):
            session['logged_in'] = True
            session['username'] = username
            session['role'] = 'admin' if username == 'admin' else 'analyst'
            flash(f'Добро пожаловать, {username}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Неверное имя пользователя или пароль', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/profile')
@login_required
def profile():
    return render_template('profile.html', username=session.get('username'), role=session.get('role'), session_id=session.get('session_id'), now=datetime.now())

@app.route('/api/items')
@login_required
def api_items():
    category = request.args.get('category_id')
    location = request.args.get('location_id')
    search = request.args.get('search')
    limit = request.args.get('limit', 100, type=int)
    offset = request.args.get('offset', 0, type=int)
    result = db_manager.get_items(category, location, search, limit, offset)
    return jsonify(result)

@app.route('/api/items/<int:item_id>')
@login_required
def api_item_detail(item_id):
    item = db_manager.get_item_by_id(item_id)
    return jsonify(item)

@app.route('/api/items', methods=['POST'])
@login_required
def api_create_item():
    if session.get('role') != 'admin':
        return jsonify({'error': 'Недостаточно прав'}), 403
    data = request.json
    success = db_manager.create_item(
        name=data.get('name'),
        category_id=data.get('category_id'),
        unit_id=data.get('unit_id'),
        current_quantity=data.get('current_quantity', 0),
        unit_price=data.get('unit_price', 0),
        min_stock=data.get('min_stock', 0),
        location_id=data.get('location_id'),
        expiry_date=data.get('expiry_date')
    )
    return jsonify({'success': success})

@app.route('/api/items/<int:item_id>', methods=['PUT'])
@login_required
def api_update_item(item_id):
    if session.get('role') != 'admin':
        return jsonify({'error': 'Недостаточно прав'}), 403
    data = request.json
    success = db_manager.update_item(
        item_id=item_id,
        name=data.get('name'),
        category_id=data.get('category_id'),
        unit_id=data.get('unit_id'),
        current_quantity=data.get('current_quantity'),
        unit_price=data.get('unit_price'),
        min_stock=data.get('min_stock'),
        location_id=data.get('location_id'),
        expiry_date=data.get('expiry_date')
    )
    return jsonify({'success': success})

@app.route('/api/items/<int:item_id>', methods=['DELETE'])
@login_required
def api_delete_item(item_id):
    if session.get('role') != 'admin':
        return jsonify({'error': 'Недостаточно прав'}), 403
    success = db_manager.delete_item(item_id)
    return jsonify({'success': success})

@app.route('/api/transactions')
@login_required
def api_transactions():
    item_id = request.args.get('item_id', type=int)
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    trans_type = request.args.get('type')
    limit = request.args.get('limit', 100, type=int)
    offset = request.args.get('offset', 0, type=int)
    result = db_manager.get_transactions(item_id, start_date, end_date, trans_type, limit, offset)
    return jsonify(result)

@app.route('/api/transactions', methods=['POST'])
@login_required
def api_add_transaction():
    if session.get('role') != 'admin':
        return jsonify({'error': 'Недостаточно прав'}), 403
    data = request.json
    success = db_manager.add_transaction(
        item_id=data.get('item_id'),
        quantity=float(data.get('quantity')),
        transaction_type=data.get('transaction_type'),
        document_number=data.get('document_number', ''),
        responsible_person=data.get('responsible_person', ''),
        comment=data.get('comment', '')
    )
    return jsonify({'success': success})

@app.route('/api/stats')
@login_required
def api_stats():
    return jsonify(db_manager.get_stats())

@app.route('/api/categories')
@login_required
def api_categories():
    return jsonify(db_manager.get_categories())

@app.route('/api/locations')
@login_required
def api_locations():
    return jsonify(db_manager.get_locations())

@app.route('/api/units')
@login_required
def api_units():
    return jsonify(db_manager.get_units())

@app.route('/api/alerts')
@login_required
def api_alerts():
    return jsonify(db_manager.get_alerts())

@app.route('/bi')
@login_required
def bi_dashboard():
    return redirect('http://localhost:8088')

if __name__ == '__main__':
    app.run(debug=True, port=5000, host='0.0.0.0')