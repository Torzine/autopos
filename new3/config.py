import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Bot Identity
    TOKEN = os.getenv('DISCORD_TOKEN')
    PREFIX = '!'
    
    # Admin Settings
    ADMIN_IDS = [1380895447702310992]  # Ganti dengan IDmu
    ADMIN_CHANNEL = 1418570948092624917  # Ganti channel ID
    # Subscription Plans
    PLANS = {
        '1 bulan': {'price': 10000, 'days': 30},
        '3 bulan': {'price': 25000, 'days': 90},
        '5 bulan': {'price': 45000, 'days': 150}
    }
    # 🎨 Embed Colors
    COLORS = {
        'success': 0x00ff00,    # Green
        'error': 0xff0000,      # Red  
        'warning': 0xffff00,    # Yellow
        'info': 0x0099ff,       # Blue
        'premium': 0x9b59b6,    # Purple
        'neutral': 0x2c2f33     # Dark
    }
    # 📦 Subscription Plans
    # PLANS = {
    #     '1 bulan': {
    #         'price': 10000, 
    #         'days': 30,
    #         'color': COLORS['info'],
    #         'emoji': '🟦'
    #     },
    #     '3 bulan': {
    #         'price': 25000, 
    #         'days': 90,
    #         'color': COLORS['premium'], 
    #         'emoji': '🟪'
    #     },
    #     '5 bulan': {
    #         'price': 45000, 
    #         'days': 150,
    #         'color': 0xff9900,  # Orange
    #         'emoji': '🟧'
    #     }
    # }