# database.py

import aiosqlite
import os
import datetime
from typing import Optional, List, Dict, Any
from cryptography.fernet import Fernet, InvalidToken

class Database:
    def __init__(self, db_path='data/bot.db'):
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.db_path = db_path
        self._connection = None
        
        encryption_key = os.getenv('ENCRYPTION_KEY')
        if not encryption_key:
            raise ValueError("ENCRYPTION_KEY tidak ditemukan di file .env")
        self.fernet = Fernet(encryption_key.encode())

    def _encrypt(self, data: str) -> str:
        return self.fernet.encrypt(data.encode()).decode()

    def _decrypt(self, encrypted_data: str) -> str:
        """
        Mendekripsi data. Jika gagal (kemungkinan data lama/plain text),
        kembalikan data aslinya untuk kompatibilitas.
        """
        try:
            return self.fernet.decrypt(encrypted_data.encode()).decode()
        except InvalidToken:
            print(f"⚠️ Ditemukan token yang tidak terenkripsi, menggunakan sebagai plain text (backward compatibility).")
            return encrypted_data

    async def get_connection(self):
        if self._connection is None:
            self._connection = await aiosqlite.connect(self.db_path)
            await self._connection.execute("PRAGMA journal_mode=WAL")
            await self._connection.execute("PRAGMA busy_timeout=5000")
        return self._connection

    async def init_db(self):
        conn = await self.get_connection()
        
        # Tabel Users
        await conn.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY AUTOINCREMENT, discord_id BIGINT NOT NULL UNIQUE,
                username TEXT, email TEXT, role TEXT DEFAULT 'user',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP, last_login DATETIME
            )
        ''')
        
        # Tabel Subscriptions
        await conn.execute('''
            CREATE TABLE IF NOT EXISTS subscriptions (
                subscription_id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
                plan_type TEXT, price REAL, start_date DATETIME DEFAULT CURRENT_TIMESTAMP,
                end_date DATETIME, status TEXT DEFAULT 'active',
                FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
            )
        ''')
        
        # Tabel Tickets
        await conn.execute('''
            CREATE TABLE IF NOT EXISTS tickets (
                ticket_id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, username TEXT,
                plan_type TEXT, proof_url TEXT, status TEXT DEFAULT 'pending',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP, resolved_at DATETIME,
                handled_by INTEGER, notes TEXT, FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        ''')
        
        # Tabel Admins
        await conn.execute('''
            CREATE TABLE IF NOT EXISTS admins (
                admin_id INTEGER PRIMARY KEY AUTOINCREMENT, discord_id BIGINT NOT NULL UNIQUE,
                username TEXT, created_at DATETIME DEFAULT CURRENT_TIMESTAMP, last_login DATETIME
            )
        ''')
        
        # Tabel Autopost Config
        await conn.execute('''
            CREATE TABLE IF NOT EXISTS user_autopost_config (
                config_id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
                user_token TEXT NOT NULL, channel_id BIGINT NOT NULL, message TEXT NOT NULL,
                interval INTEGER DEFAULT 60, variance INTEGER DEFAULT 10, is_active BOOLEAN DEFAULT true,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
            )
        ''')
        
        await conn.commit()
        print("✅ Database structure initialized!")
        
    async def get_or_create_user(self, discord_id: int, username: str) -> Dict[str, Any]:
        conn = await self.get_connection()
        async with conn.execute("SELECT * FROM users WHERE discord_id = ?", (discord_id,)) as cursor:
            user = await cursor.fetchone()
        
        if not user:
            await conn.execute("INSERT INTO users (discord_id, username) VALUES (?, ?)", (discord_id, username))
            await conn.commit()
            async with conn.execute("SELECT * FROM users WHERE discord_id = ?", (discord_id,)) as cursor:
                user = await cursor.fetchone()
        
        columns = [description[0] for description in cursor.description]
        return dict(zip(columns, user))
    
    async def update_user_login(self, discord_id: int):
        conn = await self.get_connection()
        await conn.execute(
            "UPDATE users SET last_login = datetime('now') WHERE discord_id = ?",
            (discord_id,)
        )
        await conn.commit()

    # ==================== SUBSCRIPTION MANAGEMENT ====================
    async def get_user_subscription(self, discord_id: int) -> Optional[Dict[str, Any]]:
        conn = await self.get_connection()
        
        async with conn.execute('''
            SELECT s.*, u.username 
            FROM subscriptions s
            JOIN users u ON s.user_id = u.user_id
            WHERE u.discord_id = ? AND s.status = 'active' AND s.end_date > datetime('now')
            ORDER BY s.end_date DESC
            LIMIT 1
        ''', (discord_id,)) as cursor:
            row = await cursor.fetchone()
            if row:
                columns = [description[0] for description in cursor.description]
                return dict(zip(columns, row))
            return None
    
    async def create_subscription(self, discord_id: int, plan_type: str, 
                                price: float, duration_days: int) -> bool:
        conn = await self.get_connection()
        user = await self.get_or_create_user(discord_id, "")
        if not user:
            return False
        
        user_id = user['user_id']
        start_date = datetime.datetime.now()
        end_date = start_date + datetime.timedelta(days=duration_days)
        
        await conn.execute('''
            UPDATE subscriptions SET status = 'expired' 
            WHERE user_id = ? AND status = 'active'
        ''', (user_id,))
        
        await conn.execute('''
            INSERT INTO subscriptions 
            (user_id, plan_type, price, start_date, end_date, status)
            VALUES (?, ?, ?, ?, ?, 'active')
        ''', (user_id, plan_type, price, start_date.isoformat(), end_date.isoformat()))
        
        await conn.commit()
        return True
    
    async def renew_subscription(self, discord_id: int, plan_type: str, 
                               price: float, duration_days: int) -> Dict[str, Any]:
        conn = await self.get_connection()
        
        try:
            await conn.execute("BEGIN TRANSACTION")
            
            user = await self.get_or_create_user(discord_id, "")
            if not user:
                await conn.execute("ROLLBACK")
                return {'success': False, 'error': 'User not found'}
            
            user_id = user['user_id']
            
            current_sub = await self.get_user_subscription(discord_id)
            
            start_date = datetime.datetime.now()
            if current_sub:
                current_end = datetime.datetime.fromisoformat(current_sub['end_date'])
                new_end_date = current_end + datetime.timedelta(days=duration_days)
                days_remaining = (current_end - datetime.datetime.now()).days
            else:
                new_end_date = start_date + datetime.timedelta(days=duration_days)
                days_remaining = 0
            
            await conn.execute('''
                UPDATE subscriptions 
                SET status = 'expired' 
                WHERE user_id = ? AND status = 'active'
            ''', (user_id,))
            
            await conn.execute('''
                INSERT INTO subscriptions 
                (user_id, plan_type, price, start_date, end_date, status)
                VALUES (?, ?, ?, ?, ?, 'active')
            ''', (user_id, plan_type, price, start_date.isoformat(), new_end_date.isoformat()))
            
            await conn.commit()
            
            return {
                'success': True,
                'new_end_date': new_end_date,
                'added_days': duration_days,
                'previous_remaining_days': max(0, days_remaining),
                'total_days': (new_end_date - datetime.datetime.now()).days
            }
            
        except Exception as e:
            await conn.execute("ROLLBACK")
            return {'success': False, 'error': str(e)}

    # ==================== TICKET MANAGEMENT ====================
    async def create_ticket(self, discord_id: int, username: str, 
                          plan_type: str, proof_url: str = None) -> int:
        conn = await self.get_connection()
        
        user = await self.get_or_create_user(discord_id, username)
        if not user:
            return 0
        
        cursor = await conn.execute('''
            INSERT INTO tickets 
            (user_id, username, plan_type, proof_url, status)
            VALUES (?, ?, ?, ?, 'pending')
        ''', (user['user_id'], username, plan_type, proof_url))
        
        await conn.commit()
        return cursor.lastrowid
    
    async def update_ticket_proof(self, ticket_id: int, proof_url: str):
        conn = await self.get_connection()
        await conn.execute('''
            UPDATE tickets 
            SET proof_url = ?, status = 'waiting_approval' 
            WHERE ticket_id = ?
        ''', (proof_url, ticket_id))
        await conn.commit()
    
    async def get_ticket_info(self, ticket_id: int) -> Optional[Dict[str, Any]]:
        conn = await self.get_connection()
        
        async with conn.execute('''
            SELECT t.*, u.discord_id 
            FROM tickets t
            JOIN users u ON t.user_id = u.user_id
            WHERE t.ticket_id = ?
        ''', (ticket_id,)) as cursor:
            row = await cursor.fetchone()
            if row:
                columns = [description[0] for description in cursor.description]
                return dict(zip(columns, row))
            return None
    
    async def get_pending_tickets(self) -> List[Dict[str, Any]]:
        conn = await self.get_connection()
        
        async with conn.execute('''
            SELECT t.*, u.discord_id 
            FROM tickets t
            JOIN users u ON t.user_id = u.user_id
            WHERE t.status = 'waiting_approval'
            ORDER BY t.created_at DESC
        ''') as cursor:
            rows = await cursor.fetchall()
            if rows:
                columns = [description[0] for description in cursor.description]
                return [dict(zip(columns, row)) for row in rows]
            return []
    
    async def update_ticket_status(self, ticket_id: int, status: str, 
                                 handled_by: int = None, notes: str = None):
        conn = await self.get_connection()
        
        resolved_at = datetime.datetime.now() if status in ['approved', 'rejected'] else None
        
        await conn.execute('''
            UPDATE tickets 
            SET status = ?, resolved_at = ?, handled_by = ?, notes = ?
            WHERE ticket_id = ?
        ''', (status, resolved_at, handled_by, notes, ticket_id))
        await conn.commit()

    # ==================== AUTOPOST MANAGEMENT ====================
    async def update_autopost_interval(self, config_id: int, new_interval: int):
        conn = await self.get_connection()
        await conn.execute("UPDATE user_autopost_config SET interval = ? WHERE config_id = ?", (new_interval, config_id))
        await conn.commit()
        print(f"🔩 Database updated for config_id {config_id}: Interval set to {new_interval} minutes.")

    # --- FUNGSI save_autopost_config DIHAPUS DARI SINI ---
    # Fungsi ini usang dan logikanya salah karena menghapus semua config lama.
    # Logika penyimpanan yang benar sudah ditangani di setup_modals.py.

    async def get_autopost_config(self, discord_id: int) -> Optional[Dict[str, Any]]:
        conn = await self.get_connection()
        async with conn.execute('''
            SELECT uac.*, u.discord_id FROM user_autopost_config uac
            JOIN users u ON uac.user_id = u.user_id
            WHERE u.discord_id = ? ORDER BY uac.config_id DESC LIMIT 1
        ''', (discord_id,)) as cursor:
            row = await cursor.fetchone()
            if row:
                columns = [description[0] for description in cursor.description]
                config_dict = dict(zip(columns, row))
                
                if config_dict.get('user_token'):
                    config_dict['user_token'] = self._decrypt(config_dict['user_token'])
                
                config_dict['message'] = str(config_dict.get('message', "Tidak ada pesan"))
                return config_dict
            return None
    
    async def update_autopost_status(self, config_id: int, is_active: bool):
        conn = await self.get_connection()
        await conn.execute(
            "UPDATE user_autopost_config SET is_active = ? WHERE config_id = ?",
            (is_active, config_id)
        )
        await conn.commit()

    # ==================== ADMIN MANAGEMENT ====================
    async def is_admin(self, discord_id: int) -> bool:
        conn = await self.get_connection()
        async with conn.execute(
            "SELECT admin_id FROM admins WHERE discord_id = ?", (discord_id,)
        ) as cursor:
            result = await cursor.fetchone()
            return result is not None

    # ==================== UTILITY METHODS ====================
    async def check_subscription(self, discord_id: int) -> bool:
        subscription = await self.get_user_subscription(discord_id)
        return subscription is not None

    async def close(self):
        if self._connection:
            await self._connection.close()
            self._connection = None