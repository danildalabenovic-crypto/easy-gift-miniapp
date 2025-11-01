from flask import Flask, request, jsonify, send_from_directory, g
import sqlite3
import random
import os
from datetime import datetime

app = Flask(__name__, static_folder='static')

# Админы по username (без @)
ADMINS = {'Sashabozar', 'Flaros'}

DATABASE = 'easy_gift.db'

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_id TEXT UNIQUE,
            username TEXT,
            stars INTEGER DEFAULT 0,
            level INTEGER DEFAULT 1,
            is_admin BOOLEAN DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS gifts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            image_url TEXT NOT NULL,
            stars_required INTEGER NOT NULL,
            rarity TEXT NOT NULL,
            description TEXT
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS user_gifts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            gift_id INTEGER NOT NULL,
            is_opened BOOLEAN DEFAULT 0,
            opened_at TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (gift_id) REFERENCES gifts (id)
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS cases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            image_url TEXT NOT NULL,
            stars_required INTEGER NOT NULL,
            rarity TEXT NOT NULL,
            description TEXT
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS case_rewards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id INTEGER NOT NULL,
            gift_id INTEGER NOT NULL,
            probability REAL NOT NULL,
            FOREIGN KEY (case_id) REFERENCES cases (id),
            FOREIGN KEY (gift_id) REFERENCES gifts (id)
        )
    ''')
    conn.commit()
    conn.close()

# Данные подарков (реальные NFT с IPFS или заглушки)
GIFTS_DATA = [
    {"name": "CryptoPunk #7804", "image_url": "https://ipfs.io/ipfs/QmXSNLZ8vJ9JhG6vQZv6X6X6X6X6X6X6X6X6X6X6X6X6", "stars_required": 20000, "rarity": "Легендарный", "description": "Один из самых дорогих NFT"},
    {"name": "Bored Ape #8817", "image_url": "https://ipfs.io/ipfs/QmYXSNLZ8vJ9JhG6vQZv6X6X6X6X6X6X6X6X6X6X6X6X7", "stars_required": 15000, "rarity": "Эпический", "description": "Редкий BAYC"},
    {"name": "Azuki #9605", "image_url": "https://ipfs.io/ipfs/QmZ1234567890abcdef1234567890abcdef1234567890a", "stars_required": 10000, "rarity": "Редкий", "description": "Популярный Azuki"},
    {"name": "Doodles #2491", "image_url": "https://ipfs.io/ipfs/QmA1234567890abcdef1234567890abcdef1234567890b", "stars_required": 8000, "rarity": "Необычный", "description": "Цветной Doodle"},
    {"name": "CloneX #13429", "image_url": "https://ipfs.io/ipfs/QmB1234567890abcdef1234567890abcdef1234567890c", "stars_required": 12000, "rarity": "Эпический", "description": "RTFKT x Takashi Murakami"},
]

CASES_DATA = [
    {"name": "Scary Case", "image_url": "https://placehold.co/200x200/ff0000/white?text=Scary", "stars_required": 10, "rarity": "Лимит", "description": "Пугающий кейс"},
    {"name": "Devil Case", "image_url": "https://placehold.co/200x200/8b0000/white?text=Devil", "stars_required": 99, "rarity": "Лимит", "description": "Дьявольский кейс"},
]

REWARDS_DATA = [
    {"case_id": 1, "gift_id": 1, "probability": 0.001},
    {"case_id": 1, "gift_id": 2, "probability": 0.01},
    {"case_id": 1, "gift_id": 3, "probability": 0.05},
    {"case_id": 1, "gift_id": 4, "probability": 0.2},
    {"case_id": 1, "gift_id": 5, "probability": 0.739},
]

def populate_db():
    conn = get_db_connection()
    for g in GIFTS_DATA:
        conn.execute('''
            INSERT OR IGNORE INTO gifts (name, image_url, stars_required, rarity, description)
            VALUES (?, ?, ?, ?, ?)
        ''', (g['name'], g['image_url'], g['stars_required'], g['rarity'], g['description']))
    for c in CASES_DATA:
        conn.execute('''
            INSERT OR IGNORE INTO cases (name, image_url, stars_required, rarity, description)
            VALUES (?, ?, ?, ?, ?)
        ''', (c['name'], c['image_url'], c['stars_required'], c['rarity'], c['description']))
    for r in REWARDS_DATA:
        conn.execute('''
            INSERT OR IGNORE INTO case_rewards (case_id, gift_id, probability)
            VALUES (?, ?, ?)
        ''', (r['case_id'], r['gift_id'], r['probability']))
    conn.commit()
    conn.close()

# ✅ Исправлено: замена before_first_request
@app.before_request
def setup_once():
    if not hasattr(g, 'initialized'):
        init_db()
        populate_db()
        g.initialized = True

@app.route('/')
def serve_frontend():
    return send_from_directory('static', 'index.html')

@app.route('/api/user', methods=['POST'])
def create_or_get_user():
    data = request.json
    telegram_id = data.get('telegram_id')
    username = data.get('username')

    if not telegram_id:
        return jsonify({'error': 'telegram_id required'}), 400

    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE telegram_id = ?', (telegram_id,)).fetchone()

    is_admin = 1 if username in ADMINS else 0

    if user is None:
        conn.execute('''
            INSERT INTO users (telegram_id, username, stars, is_admin)
            VALUES (?, ?, ?, ?)
        ''', (telegram_id, username, 100, is_admin))
        conn.commit()
        user = conn.execute('SELECT * FROM users WHERE telegram_id = ?', (telegram_id,)).fetchone()
    else:
        conn.execute('''
            UPDATE users SET username = ?, is_admin = ? WHERE telegram_id = ?
        ''', (username, is_admin, telegram_id))
        conn.commit()
        user = conn.execute('SELECT * FROM users WHERE telegram_id = ?', (telegram_id,)).fetchone()

    conn.close()
    return jsonify({
        'id': user['id'],
        'telegram_id': user['telegram_id'],
        'username': user['username'],
        'stars': user['stars'],
        'level': user['level'],
        'is_admin': bool(user['is_admin'])
    })

@app.route('/api/cases', methods=['GET'])
def get_cases():
    conn = get_db_connection()
    cases = conn.execute('SELECT * FROM cases').fetchall()
    conn.close()
    return jsonify([dict(c) for c in cases])

@app.route('/api/open_case', methods=['POST'])
def open_case():
    data = request.json
    user_id = data.get('user_id')
    case_id = data.get('case_id')

    if not user_id or not case_id:
        return jsonify({'error': 'user_id and case_id required'}), 400

    conn = get_db_connection()
    user = conn.execute('SELECT stars FROM users WHERE id = ?', (user_id,)).fetchone()
    if not user:
        return jsonify({'error': 'User not found'}), 404

    case = conn.execute('SELECT stars_required FROM cases WHERE id = ?', (case_id,)).fetchone()
    if not case:
        return jsonify({'error': 'Case not found'}), 404

    if user['stars'] < case['stars_required']:
        return jsonify({'error': 'Not enough stars'}), 400

    rewards = conn.execute('SELECT gift_id, probability FROM case_rewards WHERE case_id = ?', (case_id,)).fetchall()
    if not rewards:
        return jsonify({'error': 'No rewards'}), 400

    rand = random.random()
    cum = 0.0
    selected = None
    for r in rewards:
        cum += r['probability']
        if rand <= cum:
            selected = r['gift_id']
            break
    if selected is None:
        selected = rewards[0]['gift_id']

    conn.execute('UPDATE users SET stars = stars - ? WHERE id = ?', (case['stars_required'], user_id))
    conn.execute('INSERT INTO user_gifts (user_id, gift_id, opened_at) VALUES (?, ?, ?)',
                 (user_id, selected, datetime.now()))
    conn.commit()
    conn.close()

    return jsonify({'success': True, 'gift_id': selected})

@app.route('/api/admin/give-stars', methods=['POST'])
def admin_give_stars():
    data = request.json
    user_id = data.get('user_id')
    amount = data.get('amount', 0)
    if not user_id or amount <= 0:
        return jsonify({'error': 'Invalid input'}), 400

    conn = get_db_connection()
    admin = conn.execute('SELECT is_admin FROM users WHERE id = ?', (user_id,)).fetchone()
    if not admin or not admin['is_admin']:
        return jsonify({'error': 'Access denied'}), 403

    conn.execute('UPDATE users SET stars = stars + ? WHERE id = ?', (amount, user_id))
    conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/admin/give-all-gifts', methods=['POST'])
def admin_give_all_gifts():
    data = request.json
    user_id = data.get('user_id')
    if not user_id:
        return jsonify({'error': 'user_id required'}), 400

    conn = get_db_connection()
    admin = conn.execute('SELECT is_admin FROM users WHERE id = ?', (user_id,)).fetchone()
    if not admin or not admin['is_admin']:
        return jsonify({'error': 'Access denied'}), 403

    gifts = conn.execute('SELECT id FROM gifts').fetchall()
    for g in gifts:
        conn.execute('INSERT INTO user_gifts (user_id, gift_id, opened_at) VALUES (?, ?, ?)',
                     (user_id, g['id'], datetime.now()))
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'count': len(gifts)})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=True, host='0.0.0.0', port=port)