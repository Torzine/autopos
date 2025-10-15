import discord
from discord.ext import commands
from config import Config
from database import Database
import os
import sys
import datetime

# Fix import path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

class AutoPosBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        super().__init__(command_prefix=Config.PREFIX, intents=intents)
        self.db = Database()
        self.launch_time = datetime.datetime.now() 

    async def setup_hook(self):
        await self.db.init_db()
        print("✅ Database initialized and migrated!")

        # --- PERBAIKAN: Pemuat Cog Otomatis ---
        print("⌛ Loading cogs...")
        # Loop melalui semua file di dalam folder 'cogs'
        for filename in os.listdir('./cogs'):
            # Cek jika file adalah file Python dan bukan file special (seperti __init__.py)
            if filename.endswith('.py') and not filename.startswith('__'):
                try:
                    # Muat cog dengan format 'cogs.namafile' (tanpa .py)
                    await self.load_extension(f'cogs.{filename[:-3]}')
                    print(f"✅ Loaded cog: cogs.{filename[:-3]}")
                except Exception as e:
                    print(f"❌ Failed to load cog {filename}: {e}")
        # --- AKHIR PERBAIKAN ---

        # Sinkronisasi slash commands
        try:
            if hasattr(Config, 'DEV_GUILD_ID') and Config.DEV_GUILD_ID != 0:
                guild = discord.Object(id=Config.DEV_GUILD_ID)
                self.tree.copy_global_to(guild=guild)
                synced = await self.tree.sync(guild=guild)
                print(f"✅ Slash commands synced to Development Guild ({Config.DEV_GUILD_ID})! {len(synced)} commands")
            else:
                synced = await self.tree.sync()
                print(f"✅ Slash commands synced globally! {len(synced)} commands")
        except Exception as e:
            print(f"❌ Failed to sync commands: {e}")

    async def on_ready(self):
        print(f"""
   ╔══════════════════════════════╗
   ║      AUTOPOST  v2.0          ║
   ║    🚀 SYSTEM ONLINE          ║
   ╚══════════════════════════════╝
   👤 Logged in: {self.user.name}
   🆔 Bot ID: {self.user.id}
   📊 Servers: {len(self.guilds)}
   ⚡ Slash Commands Ready: {len(self.tree.get_commands())}
   ⏰ Ready: {discord.utils.utcnow().strftime('%Y-%m-%d %H:%M:%S')}
        """)

    async def close(self):
        """Ensure DB closed properly when bot shuts down"""
        await self.db.close()
        await super().close()

if __name__ == "__main__":
    bot = AutoPosBot()
    try:
        bot.run(Config.TOKEN)
    except KeyboardInterrupt:
        print("🛑 Bot dihentikan oleh user")