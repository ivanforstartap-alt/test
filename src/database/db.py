import sqlite3
import logging
from typing import List, Dict, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

class Database:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY,
                    telegram_id INTEGER UNIQUE NOT NULL,
                    username TEXT,
                    first_name TEXT,
                    last_name TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS cards (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    description TEXT NOT NULL,
                    price REAL NOT NULL,
                    photo_path TEXT,
                    status TEXT DEFAULT 'pending',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    moderated_at TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users (telegram_id)
                )
            ''')
            
            conn.commit()
            logger.info("Database initialized")
    
    def add_user(self, telegram_id: int, username: str = None, first_name: str = None, last_name: str = None):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            try:
                cursor.execute('''
                    INSERT OR IGNORE INTO users (telegram_id, username, first_name, last_name)
                    VALUES (?, ?, ?, ?)
                ''', (telegram_id, username, first_name, last_name))
                conn.commit()
                logger.info(f"User {telegram_id} added to database")
            except Exception as e:
                logger.error(f"Error adding user: {e}")
    
    def add_card(self, user_id: int, name: str, description: str, price: float, photo_path: str = None):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            try:
                cursor.execute('''
                    INSERT INTO cards (user_id, name, description, price, photo_path)
                    VALUES (?, ?, ?, ?, ?)
                ''', (user_id, name, description, price, photo_path))
                conn.commit()
                card_id = cursor.lastrowid
                logger.info(f"Card {card_id} added for user {user_id}")
                return card_id
            except Exception as e:
                logger.error(f"Error adding card: {e}")
                return None
    
    def get_user_cards(self, user_id: int, status: str = None) -> List[Dict]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            if status:
                cursor.execute('''
                    SELECT * FROM cards WHERE user_id = ? AND status = ?
                    ORDER BY created_at DESC
                ''', (user_id, status))
            else:
                cursor.execute('''
                    SELECT * FROM cards WHERE user_id = ?
                    ORDER BY created_at DESC
                ''', (user_id,))
            
            return [dict(row) for row in cursor.fetchall()]
    
    def get_all_cards(self, status: str = None) -> List[Dict]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            if status:
                cursor.execute('''
                    SELECT * FROM cards WHERE status = ?
                    ORDER BY created_at DESC
                ''', (status,))
            else:
                cursor.execute('''
                    SELECT * FROM cards ORDER BY created_at DESC
                ''')
            
            return [dict(row) for row in cursor.fetchall()]
    
    def get_card_by_id(self, card_id: int) -> Optional[Dict]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM cards WHERE id = ?', (card_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def update_card_status(self, card_id: int, status: str):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE cards SET status = ?, moderated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', (status, card_id))
            conn.commit()
            logger.info(f"Card {card_id} status updated to {status}")
    
    def update_card_field(self, card_id: int, field: str, value: str):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(f'''
                UPDATE cards SET {field} = ? WHERE id = ?
            ''', (value, card_id))
            conn.commit()
            logger.info(f"Card {card_id} field {field} updated")
    
    def delete_card(self, card_id: int):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM cards WHERE id = ?', (card_id,))
            conn.commit()
            logger.info(f"Card {card_id} deleted")
    
    def get_user_stats(self) -> List[Dict]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('''
                SELECT 
                    u.telegram_id,
                    u.username,
                    u.first_name,
                    COUNT(c.id) as total_cards,
                    COUNT(CASE WHEN c.status = 'approved' THEN 1 END) as approved_cards,
                    COUNT(CASE WHEN c.status = 'rejected' THEN 1 END) as rejected_cards
                FROM users u
                LEFT JOIN cards c ON u.telegram_id = c.user_id
                GROUP BY u.telegram_id, u.username, u.first_name
                ORDER BY total_cards DESC
            ''')
            return [dict(row) for row in cursor.fetchall()]
