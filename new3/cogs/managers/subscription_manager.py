import datetime
from database import Database

class SubscriptionLogic:
    def __init__(self, db: Database):
        self.db = db
    
    async def calculate_new_subscription(self, user_id, new_plan_days):
        """Hitung subscription baru dengan memperhitungkan sisa hari - DIPERBAIKI"""
        
        # Dapatkan subscription yang ada
        current_sub = await self.db.get_user_subscription(user_id)
        
        if not current_sub:
            # Jika tidak ada subscription, buat baru dari hari ini
            start_date = datetime.datetime.now()
            end_date = start_date + datetime.timedelta(days=new_plan_days)
            return start_date, end_date
        
        # Parse data current subscription (SEKARANG DICTIONARY)
        current_end_date = datetime.datetime.fromisoformat(current_sub['end_date'])
        current_start_date = datetime.datetime.fromisoformat(current_sub['start_date'])
        
        now = datetime.datetime.now()
        
        # Jika subscription masih aktif
        if current_end_date > now:
            # Tambah hari dari current end date
            days_remaining = (current_end_date - now).days
            new_end_date = current_end_date + datetime.timedelta(days=new_plan_days)
            
            return current_start_date, new_end_date, days_remaining
        else:
            # Subscription sudah expired, buat baru
            start_date = datetime.datetime.now()
            end_date = start_date + datetime.timedelta(days=new_plan_days)
            return start_date, end_date, 0
    
    async def get_subscription_status(self, user_id):
        """Dapatkan status subscription yang detail - DIPERBAIKI"""
        
        sub_data = await self.db.get_user_subscription(user_id)
        
        if not sub_data:
            return {
                'has_subscription': False,
                'status': 'Tidak aktif',
                'days_left': 0,
                'total_days': 0,
                'end_date': None,
                'plan_type': None
            }
        
        try:
            # ✅ PERBAIKAN: Sekarang sub_data adalah DICTIONARY, bukan tuple
            start_date = datetime.datetime.fromisoformat(sub_data['start_date'])
            end_date = datetime.datetime.fromisoformat(sub_data['end_date'])
            now = datetime.datetime.now()
            
            days_left = max(0, (end_date - now).days)
            total_days = (end_date - start_date).days
            
            if days_left > 0:
                status = "Aktif"
            else:
                status = "Kadaluarsa"
            
            return {
                'has_subscription': True,
                'status': status,
                'days_left': days_left,
                'total_days': total_days,
                'end_date': end_date,
                'plan_type': sub_data['plan_type'],
                'start_date': start_date
            }
        except KeyError as e:
            print(f"❌ Error parsing subscription data: {e}")
            print(f"🔍 Data yang diterima: {sub_data}")
            return {
                'has_subscription': False,
                'status': 'Error parsing data',
                'days_left': 0,
                'total_days': 0,
                'end_date': None,
                'plan_type': None
            }
        except Exception as e:
            print(f"❌ Unexpected error in get_subscription_status: {e}")
            return {
                'has_subscription': False,
                'status': 'Error',
                'days_left': 0,
                'total_days': 0,
                'end_date': None,
                'plan_type': None
            }
    
    async def renew_subscription(self, user_id, plan_type, plan_days):
        """Renew subscription dengan logic yang benar - DIPERBAIKI"""
        
        start_date, end_date, remaining_days = await self.calculate_new_subscription(user_id, plan_days)
        
        # Simpan ke database - PERBAIKI PARAMETER
        # Method create_subscription di database.py butuh price, tapi kita tidak punya di sini
        # Kita perlu mendapatkan harga dari config
        from config import Config
        plan_data = Config.PLANS.get(plan_type, {'price': 0})
        price = plan_data['price']
        
        success = await self.db.create_subscription(user_id, plan_type, price, plan_days)
        
        if not success:
            raise Exception("Gagal membuat subscription di database")
        
        return {
            'new_end_date': end_date,
            'added_days': plan_days,
            'previous_remaining_days': remaining_days,
            'total_days_now': (end_date - start_date).days
        }
    
    async def check_subscription(self, user_id):
        """Cek subscription yang kompatibel dengan database - DIPERBAIKI"""
        sub_data = await self.db.get_user_subscription(user_id)
        return sub_data is not None