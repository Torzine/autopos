import discord
from discord.ext import commands
from discord import app_commands
from config import Config
import aiosqlite
import asyncio
import random
import time
import threading
import aiohttp
from datetime import datetime

class Autopost(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.setup_sessions = {}
        self.waiting_for_token = set()
    
    # 🔧 SLASH COMMAND: /setup_autopost
    @app_commands.command(name="setup_autopost", description="Setup autopost system dengan user token")
    async def setup_autopost(self, interaction: discord.Interaction):
        """Setup autopost dengan modal UI - VERSI BARU"""
        
        # Cek subscription
        if not await self.bot.db.check_subscription(interaction.user.id):
            embed = discord.Embed(
                title="❌ **SUBSCRIPTION DIBUTUHKAN**",
                description="Anda perlu berlangganan untuk menggunakan fitur autopost!",
                color=Config.COLORS['error']
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        # Tampilkan modal setup
        from cogs.modals.setup_modals import AutopostSetupModal
        modal = AutopostSetupModal(self.bot)
        await interaction.response.send_modal(modal)

    # 📊 SLASH COMMAND: /autopost_status
    @app_commands.command(name="autopost_status", description="Lihat status autopost Anda")
    async def autopost_status(self, interaction: discord.Interaction):
        """Lihat status autopost"""
        await interaction.response.defer(ephemeral=True)
        
        try:
            # Dapatkan config autopost user
            config = await self.get_user_autopost_config(interaction.user.id)
            
            if not config:
                embed = discord.Embed(
                    title="❌ **TIDAK ADA KONFIGURASI**",
                    description="Anda belum setup autopost! Gunakan `/setup_autopost`",
                    color=Config.COLORS['error']
                )
                await interaction.followup.send(embed=embed)
                return
            
            # Dapatkan status dari autopost manager
            manager = self.bot.get_cog('AutopostManager')
            is_running = False
            if manager:
                is_running = config['config_id'] in manager.active_posts
            
            embed = discord.Embed(
                title="📊 **STATUS AUTOPOST**",
                color=Config.COLORS['info']
            )
            
            embed.add_field(name="🔧 Status", value="🟢 Berjalan" if is_running else "🔴 Berhenti", inline=True)
            embed.add_field(name="📺 Channel", value=f"<#{config['channel_id']}>", inline=True)
            embed.add_field(name="⏰ Interval", value=f"{config['interval']}±{config['variance']}m", inline=True)
            embed.add_field(name="💬 Pesan", value=f"```{config['message'][:100]}...```", inline=False)
            embed.add_field(name="🔐 Token Status", value="✅ Valid" if config.get('is_valid', True) else "❌ Invalid", inline=True)
            
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            error_embed = discord.Embed(
                title="❌ **ERROR**",
                description=f"Terjadi error: {str(e)}",
                color=Config.COLORS['error']
            )
            await interaction.followup.send(embed=error_embed)

    # ▶️ SLASH COMMAND: /start_autopost
    @app_commands.command(name="start_autopost", description="Mulai autopost Anda")
    async def start_autopost(self, interaction: discord.Interaction):
        """Mulai autopost"""
        await interaction.response.defer(ephemeral=True)
        
        try:
            manager = self.bot.get_cog('AutopostManager')
            if not manager:
                await interaction.followup.send("❌ Autopost manager tidak tersedia")
                return
            
            # Mulai autopost untuk user ini
            config = await self.get_user_autopost_config(interaction.user.id)
            if not config:
                await interaction.followup.send("❌ Anda belum setup autopost!")
                return
            
            success = await manager.start_user_autopost(interaction.user.id)
            
            if success:
                embed = discord.Embed(
                    title="🚀 **AUTOPOST DIMULAI**",
                    description="Autopost Anda telah diaktifkan!",
                    color=Config.COLORS['success']
                )
            else:
                embed = discord.Embed(
                    title="❌ **GAGAL MEMULAI**",
                    description="Gagal memulai autopost. Coba lagi nanti.",
                    color=Config.COLORS['error']
                )
            
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            error_embed = discord.Embed(
                title="❌ **ERROR**",
                description=f"Terjadi error: {str(e)}",
                color=Config.COLORS['error']
            )
            await interaction.followup.send(embed=error_embed)

    # ⏹️ SLASH COMMAND: /stop_autopost
    @app_commands.command(name="stop_autopost", description="Hentikan autopost Anda")
    async def stop_autopost(self, interaction: discord.Interaction):
        """Hentikan autopost"""
        await interaction.response.defer(ephemeral=True)
        
        try:
            manager = self.bot.get_cog('AutopostManager')
            if not manager:
                await interaction.followup.send("❌ Autopost manager tidak tersedia")
                return
            
            success = await manager.stop_user_autopost(interaction.user.id)
            
            if success:
                embed = discord.Embed(
                    title="🛑 **AUTOPOST DIHENTIKAN**",
                    description="Autopost Anda telah dihentikan!",
                    color=Config.COLORS['warning']
                )
            else:
                embed = discord.Embed(
                    title="❌ **GAGAL MENGHEMTIKAN**",
                    description="Gagal menghentikan autopost. Coba lagi nanti.",
                    color=Config.COLORS['error']
                )
            
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            error_embed = discord.Embed(
                title="❌ **ERROR**",
                description=f"Terjadi error: {str(e)}",
                color=Config.COLORS['error']
            )
            await interaction.followup.send(embed=error_embed)

    # 📈 SLASH COMMAND: /autopost_stats
    @app_commands.command(name="autopost_stats", description="Lihat statistik autopost")
    async def autopost_stats(self, interaction: discord.Interaction):
        """Lihat statistik autopost"""
        await interaction.response.defer(ephemeral=True)
        
        try:
            manager = self.bot.get_cog('AutopostManager')
            if not manager:
                await interaction.followup.send("❌ Autopost manager tidak tersedia")
                return
            
            stats = await manager.get_user_stats(interaction.user.id)
            
            embed = discord.Embed(
                title="📈 **STATISTIK AUTOPOST**",
                color=Config.COLORS['premium']
            )
            
            if stats:
                embed.add_field(name="📤 Total Post", value=stats.get('total_posts', 0), inline=True)
                embed.add_field(name="🟢 Success", value=stats.get('success_count', 0), inline=True)
                embed.add_field(name="🔴 Failed", value=stats.get('failed_count', 0), inline=True)
                embed.add_field(name="⏱️ Uptime", value=stats.get('uptime', 'Unknown'), inline=True)
            else:
                embed.add_field(name="ℹ️ Info", value="Tidak ada data statistik tersedia", inline=False)
            
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            error_embed = discord.Embed(
                title="❌ **ERROR**",
                description=f"Terjadi error: {str(e)}",
                color=Config.COLORS['error']
            )
            await interaction.followup.send(embed=error_embed)

    # 🔧 HELPER METHODS
    async def get_user_autopost_config(self, discord_id):
        """Dapatkan config autopost user - DIPERBAIKI"""
        try:
            conn = await self.bot.db.get_connection()
            async with conn.execute('''
                SELECT uac.*, u.discord_id 
                FROM user_autopost_config uac
                JOIN users u ON uac.user_id = u.user_id
                WHERE u.discord_id = ?
            ''', (discord_id,)) as cursor:
                row = await cursor.fetchone()
                if row:
                    columns = [description[0] for description in cursor.description]
                    return dict(zip(columns, row))
                return None
        except Exception as e:
            print(f"❌ Error getting user config: {e}")
            return None

async def setup(bot):
    await bot.add_cog(Autopost(bot))