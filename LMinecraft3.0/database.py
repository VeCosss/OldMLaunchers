"""
Менеджер базы данных
"""
import sqlite3
import json
from datetime import datetime

class Database:
    def __init__(self, db_path="launcher.db"):
        self.db_path = db_path
        self.init_db()
    
    def init_db(self):
        """Инициализация базы данных"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Таблица настроек
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Таблица профилей
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE,
                uuid TEXT,
                is_active BOOLEAN DEFAULT 0,
                last_used TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Таблица истории
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                version TEXT,
                username TEXT,
                launch_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                play_time INTEGER DEFAULT 0
            )
        ''')
        
        conn.commit()
        conn.close()
        
        # Настройки по умолчанию
        defaults = {
            "username": "Player",
            "ram": "4096M",
            "java_path": "java",
            "extra_args": "-XX:+UseG1GC -XX:+UnlockExperimentalVMOptions -XX:G1NewSizePercent=20 -XX:G1ReservePercent=20 -XX:MaxGCPauseMillis=50 -XX:G1HeapRegionSize=32M",
            "fullscreen": "false",
            "auto_hide": "false"
        }
        
        for key, value in defaults.items():
            if not self.get_setting(key):
                self.save_setting(key, value)
    
    def save_setting(self, key, value):
        """Сохранение настройки"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO settings (key, value, updated_at)
            VALUES (?, ?, CURRENT_TIMESTAMP)
        ''', (key, str(value)))
        conn.commit()
        conn.close()
    
    def get_setting(self, key, default=None):
        """Получение настройки"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT value FROM settings WHERE key = ?', (key,))
        result = cursor.fetchone()
        conn.close()
        return result[0] if result else default
    
    def get_all_settings(self):
        """Получение всех настроек"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT key, value FROM settings')
        results = cursor.fetchall()
        conn.close()
        return dict(results)
    
    def add_history(self, version, username):
        """Добавление записи в историю"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO history (version, username, launch_time)
            VALUES (?, ?, CURRENT_TIMESTAMP)
        ''', (version, username))
        conn.commit()
        conn.close()
    
    def get_history(self, limit=50):
        """Получение истории"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM history ORDER BY launch_time DESC LIMIT ?
        ''', (limit,))
        results = cursor.fetchall()
        conn.close()
        return results