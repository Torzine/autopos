# cogs/autopost_manager.py

import discord
from discord.ext import commands, tasks
from config import Config
import asyncio
import random
import time
import threading
import aiohttp
from datetime import datetime, timedelta
import requests
import math

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/109.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/109.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/110.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/108.0.0.0 Safari/537.36",
]

class AutopostManager(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.active_posts = {}
        self.posting_active = False
        self.user_stats = {}
        self.monitor_task = None
        self.sleep_schedules = {}
        self.session = None

    async def cog_load(self):
        self.session = aiohttp.ClientSession()
        self.monitor_task = self.autopost_monitor.start()
        print("✅ Autopost Manager started")
    
    def cog_unload(self):
        if self.monitor_task:
            self.autopost_monitor.cancel()
        
        if self.session:
            asyncio.create_task(self.session.close())
            
        self.stop_all_autoposts()
        print("🛑 Autopost Manager stopped")
        
    @tasks.loop(seconds=30)
    async def autopost_monitor(self):
        try:
            active_configs = await self.get_active_configs()
            
            if active_configs and not self.posting_active:
                self.posting_active = True
                print("🌅 Activated posting_active - ada config aktif")
            elif not active_configs and self.posting_active:
                self.posting_active = False
                print("🌙 Deactivated posting_active - tidak ada config aktif")
            
            if not self.posting_active:
                return
                
            for config in active_configs:
                config_id = config['config_id']
                
                if config_id not in self.active_posts or not self.active_posts[config_id][0].is_alive():
                    if config.get('user_token'):
                        if await self.verify_token_still_valid(config['user_token'], config['channel_id']):
                            stop_event = threading.Event()
                            thread = threading.Thread(
                                target=self.run_autopost_thread,
                                args=(config, stop_event),
                                daemon=True
                            )
                            self.active_posts[config_id] = (thread, stop_event)
                            thread.start()
                            print(f"🚀 Started autopost for config {config_id} (auto-start from DB)")
                        else:
                            print(f"❌ Token invalid for config {config_id}, disabling config")
                            await self.disable_config(config_id)
                    else:
                        print(f"❌ Token missing for config {config_id}, disabling config")
                        await self.disable_config(config_id)
                        
        except Exception as e:
            print(f"❌ Error in autopost monitor: {e}")

    def run_autopost_thread(self, config, stop_event):
            config_id = config['config_id']
            print(f"🚀 Starting autopost thread for config {config_id}")

            while not stop_event.is_set():
                try:
                    if not self.should_continue_posting(config_id):
                        print(f"🛑 Stopping autopost thread for config {config_id} based on DB status.")
                        break

                    now = datetime.now()
                    if config_id not in self.sleep_schedules or now > self.sleep_schedules[config_id][1]:
                        sleep_start = datetime.now() + timedelta(hours=random.uniform(10, 16))
                        sleep_end = sleep_start + timedelta(hours=random.uniform(7, 9))
                        self.sleep_schedules[config_id] = (sleep_start, sleep_end)
                        print(f"😴 New sleep schedule for {config_id}: {sleep_start.strftime('%H:%M')} to {sleep_end.strftime('%H:%M')}")

                    sleep_start, sleep_end = self.sleep_schedules[config_id]
                    if sleep_start <= now < sleep_end:
                        sleep_duration = (sleep_end - now).total_seconds()
                        print(f"😴 Config {config_id} is sleeping. Waking up in {sleep_duration / 3600:.2f} hours.")
                        stop_event.wait(sleep_duration)
                        continue

                    future = asyncio.run_coroutine_threadsafe(self.calculate_next_post_time(config), self.bot.loop)
                    interval_seconds = future.result()

                    stop_event.wait(interval_seconds)

                    if stop_event.is_set():
                        break
                    future = asyncio.run_coroutine_threadsafe(self.execute_post(config), self.bot.loop)
                    future.result()

                except Exception as e:
                    print(f"❌ Error in autopost thread for config {config_id}: {e}")
                    time.sleep(60)

    async def execute_post(self, config):
        if not self.session:
            print("❌ aiohttp.ClientSession is not initialized. Skipping post.")
            return

        try:
            user_token = config.get('user_token')
            if not user_token or user_token == "DECRYPTION_FAILED":
                print(f"❌ Skipping post for config {config['config_id']} due to invalid token.")
                await self.disable_config(config['config_id'])
                return

            channel_id = config['channel_id']
            message = config['message']
            
            headers = {"Authorization": user_token, "Content-Type": "application/json", "User-Agent": random.choice(USER_AGENTS)}
            
            typing_url = f"https://discord.com/api/v10/channels/{channel_id}/typing"
            try:
                async with self.session.post(typing_url, headers={"Authorization": user_token}, timeout=5) as resp:
                    if resp.status != 204:
                         print(f"⚠️ Typing indicator returned status {resp.status}")
                
                typing_duration = min(max(1, len(message) / 10), 7)
                await asyncio.sleep(random.uniform(typing_duration * 0.8, typing_duration * 1.2))
            except Exception as e:
                print(f"⚠️ Could not send typing indicator: {e}")

            post_url = f"https://discord.com/api/v10/channels/{channel_id}/messages"
            data = {"content": message}
            
            async with self.session.post(post_url, headers=headers, json=data, timeout=30) as response:
                success = response.status in (200, 201, 204)
                print(f"📤 Post to {channel_id}: {'Success' if success else 'Failed'} ({response.status})")
            
            if 'user_id' in config:
                self.update_user_stats(config['user_id'], success)
            
        except Exception as e:
            print(f"❌ Error posting to {config.get('channel_id', 'N/A')}: {e}")
            if 'user_id' in config:
                self.update_user_stats(config['user_id'], False)
    
    def update_user_stats(self, user_id, success):
        if user_id not in self.user_stats:
            self.user_stats[user_id] = {'total_posts': 0, 'success_count': 0, 'failed_count': 0}
        self.user_stats[user_id]['total_posts'] += 1
        if success: self.user_stats[user_id]['success_count'] += 1
        else: self.user_stats[user_id]['failed_count'] += 1

    def should_continue_posting(self, config_id):
        if not self.posting_active or config_id not in self.active_posts:
            return False
        
        async def check_db():
            conn = await self.bot.db.get_connection()
            async with conn.execute("SELECT is_active FROM user_autopost_config WHERE config_id = ?", (config_id,)) as cursor:
                result = await cursor.fetchone()
                return not (result and result[0] == 0)

        try:
            future = asyncio.run_coroutine_threadsafe(check_db(), self.bot.loop)
            is_active = future.result(timeout=10)
            return is_active
        except Exception as e:
            print(f"❌ Error checking DB status for config {config_id}: {e}")
            return True

    async def calculate_next_post_time(self, config):
        try:
            safe_interval, safe_variance = await self.calculate_safe_interval(config)
            
            base_interval_seconds = int(safe_interval * 60)
            variance_seconds = int(safe_variance * 60)
            
            random_addition = random.randint(1, variance_seconds) if variance_seconds > 0 else 0
            total_interval = base_interval_seconds + random_addition
            total_interval = max(total_interval, 60)
            
            total_interval_minutes = total_interval / 60
            
            print(f"⏰ Next post in: {total_interval_minutes:.1f} menit (base: {safe_interval}m, variance: +{safe_variance}m)")
            
            return total_interval
            
        except Exception as e:
            print(f"❌ Error calculating next post time: {e}")
            return 300

    async def calculate_safe_interval(self, config):
        try:
            config_id = config['config_id']
            slowmode_seconds = await self.detect_channel_slowmode(
                config.get('user_token'), 
                config['channel_id']
            )
            
            user_interval = config['interval']
            user_variance = config['variance']
            
            if user_interval <= 0: user_interval = 5
            if user_variance < 0: user_variance = 2
            
            user_interval_seconds = user_interval * 60
            
            if slowmode_seconds <= 0:
                return max(user_interval, 1), min(user_variance, user_interval * 0.5)
            
            required_min_seconds = slowmode_seconds + 60
            
            if user_interval_seconds < required_min_seconds:
                slowmode_minutes = slowmode_seconds / 60
                required_min_minutes = required_min_seconds / 60
                
                new_safe_interval = math.ceil(required_min_minutes)

                await self.bot.db.update_autopost_interval(config_id, new_safe_interval)
                
                config['interval'] = new_safe_interval
                
                safe_variance = min(user_variance, new_safe_interval * 0.3)
                
                print(f"🚨 SLOWMODE ADJUSTMENT & DB UPDATE:")
                print(f"   • User interval {user_interval}m < Slowmode {slowmode_minutes:.1f}m")
                print(f"   • Interval di database diubah menjadi: {new_safe_interval} menit")
                
                return new_safe_interval, safe_variance
            else:
                safe_variance = min(user_variance, user_interval * 0.5)
                return user_interval, safe_variance
                
        except Exception as e:
            print(f"❌ Error calculating safe interval: {e}")
            return 5, 2

    async def detect_channel_slowmode(self, user_token, channel_id):
        if not user_token or not self.session: return 0
        try:
            url = f"https://discord.com/api/v10/channels/{channel_id}"
            headers = {"Authorization": user_token}
            async with self.session.get(url, headers=headers, timeout=10) as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get('rate_limit_per_user', 0)
                return 0
        except:
            return 0

    async def get_active_configs(self):
        try:
            conn = await self.bot.db.get_connection()
            async with conn.execute('''
                SELECT uac.*, u.discord_id 
                FROM user_autopost_config uac
                JOIN users u ON uac.user_id = u.user_id
                WHERE uac.is_active = TRUE
            ''') as cursor:
                rows = await cursor.fetchall()
                if not rows: return []
                
                columns = [description[0] for description in cursor.description]
                configs = []
                for row in rows:
                    config_dict = dict(zip(columns, row))
                    try:
                        config_dict['user_token'] = self.bot.db._decrypt(config_dict['user_token'])
                    except Exception:
                        print(f"Gagal dekripsi token untuk config {config_dict['config_id']}, menonaktifkan...")
                        await self.disable_config(config_dict['config_id'])
                        continue
                    configs.append(config_dict)
                return configs
        except Exception as e:
            print(f"❌ Error getting active configs: {e}")
            return []
            
    async def disable_config(self, config_id):
        try:
            conn = await self.bot.db.get_connection()
            await conn.execute("UPDATE user_autopost_config SET is_active = FALSE WHERE config_id = ?", (config_id,))
            await conn.commit()
            print(f"Disabled config {config_id} in database.")
        except Exception as e:
            print(f"❌ Error disabling config {config_id}: {e}")

    async def start_user_autopost(self, user_id):
        try:
            user_data = await self.bot.db.get_or_create_user(user_id, "")
            if not user_data:
                return False
            
            conn = await self.bot.db.get_connection()
            await conn.execute(
                "UPDATE user_autopost_config SET is_active = TRUE WHERE user_id = ?",
                (user_data['user_id'],)
            )
            await conn.commit()
            
            self.posting_active = True
            
            return True
        except Exception as e:
            print(f"❌ Error starting autopost: {e}")
            return False

    async def stop_user_autopost(self, user_id):
        try:
            user_data = await self.bot.db.get_or_create_user(user_id, "")
            if not user_data:
                return False

            config = await self.get_user_config(user_id)
            if not config:
                return False

            config_id = config['config_id']
            
            conn = await self.bot.db.get_connection()
            await conn.execute(
                "UPDATE user_autopost_config SET is_active = FALSE WHERE config_id = ?",
                (config_id,)
            )
            await conn.commit()
            
            await self.stop_autopost_thread(config_id)
            
            print(f"✅ Stopped autopost for user {user_id}, config {config_id}")
            return True
            
        except Exception as e:
            print(f"❌ Error stopping autopost for user {user_id}: {e}")
            return False

    async def stop_autopost_thread(self, config_id):
        if config_id in self.active_posts:
            _thread, stop_event = self.active_posts.pop(config_id)
            stop_event.set()
            print(f"🛑 Signalled thread for config {config_id} to stop.")
        
        active_configs = await self.get_active_configs()
        if not active_configs:
            self.posting_active = False
            print("🌙 No active configs, setting posting_active to False")

    async def verify_token_still_valid(self, user_token, channel_id):
        if not self.session: return False
        try:
            url = f"https://discord.com/api/v10/channels/{channel_id}"
            headers = {"Authorization": user_token}
            async with self.session.get(url, headers=headers, timeout=10) as response:
                return response.status == 200
        except:
            return False

    async def get_user_config(self, user_id):
        try:
            conn = await self.bot.db.get_connection()
            async with conn.execute('''
                SELECT uac.*, u.discord_id 
                FROM user_autopost_config uac
                JOIN users u ON uac.user_id = u.user_id
                WHERE u.discord_id = ?
                ORDER BY uac.config_id DESC
                LIMIT 1
            ''', (user_id,)) as cursor:
                row = await cursor.fetchone()
                if row:
                    columns = [description[0] for description in cursor.description]
                    config_dict = dict(zip(columns, row))
                    
                    if 'message' in config_dict and config_dict['message'] is not None:
                        config_dict['message'] = str(config_dict['message'])
                    else:
                        config_dict['message'] = "Tidak ada pesan"
                        
                    return config_dict
                return None
        except Exception as e:
            print(f"❌ Error getting user config: {e}")
            return None

    async def get_user_stats(self, user_id):
        try:
            user_data = await self.bot.db.get_or_create_user(user_id, "")
            if user_data and user_data['user_id'] in self.user_stats:
                return self.user_stats[user_data['user_id']]
            return {}
        except Exception as e:
            print(f"❌ Error getting stats: {e}")
            return {}

    def stop_all_autoposts(self):
        self.posting_active = False
        for _thread, stop_event in self.active_posts.values():
            stop_event.set()
        self.active_posts.clear()

async def setup(bot):
    await bot.add_cog(AutopostManager(bot))