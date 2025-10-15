import discord
from discord.ext import commands
from discord import app_commands
from config import Config
from cogs.views.manager_views import ManagerView
from cogs.views.config_views import ConfigSelectView

class SetupManager(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
    
    # 🔧 SLASH COMMAND: /autopost_manager - Panel utama manager autopost
    @app_commands.command(name="manager", description="Panel manager autopost interaktif")
    async def manager(self, interaction: discord.Interaction):
        """Panel manager utama dengan button interaktif"""
        
        # Cek subscription
        if not await self.bot.db.check_subscription(interaction.user.id):
            embed = discord.Embed(
                title="❌ **SUBSCRIPTION DIBUTUHKAN**",
                description="Anda perlu berlangganan untuk menggunakan fitur autopost!",
                color=Config.COLORS['error']
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        # Dapatkan config user
        configs = await self.get_user_configs(interaction.user.id)
        has_config = len(configs) > 0
        
        embed = discord.Embed(
            title="⚙️ **MANAGER AUTOPOST**",
            description="Kelola sistem autopost Anda dengan mudah",
            color=Config.COLORS['info']
        )
        
        # Status info
        if has_config:
            active_configs = [c for c in configs if c.get('is_active', False)]
            embed.add_field(
                name="📊 **STATUS SISTEM**",
                value=f"**Total Config:** {len(configs)}\n"
                      f"**Aktif:** {len(active_configs)}\n"
                      f"**Non-aktif:** {len(configs) - len(active_configs)}",
                inline=False
            )
            
            # Tampilkan config terbaru
            latest_config = configs[0]
            status = "🟢 Aktif" if latest_config.get('is_active') else "🔴 Non-aktif"
            embed.add_field(
                name="📺 **CONFIG TERAKHIR**",
                value=f"**Channel:** <#{latest_config['channel_id']}>\n"
                      f"**Interval:** {latest_config['interval']}±{latest_config['variance']}m\n"
                      f"**Status:** {status}",
                inline=False
            )
        else:
            embed.add_field(
                name="ℹ️ **INFO**",
                value="Anda belum memiliki konfigurasi autopost.\nGunakan tombol **Setup Baru** untuk memulai!",
                inline=False
            )
        
        # Buat view dengan button
        view = ManagerView(self.bot, interaction.user.id, configs)
        
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    # ✏️ SLASH COMMAND: /edit_config - Edit config yang sudah ada
    @app_commands.command(name="edit_config", description="Edit konfigurasi autopost yang sudah ada")
    async def edit_config(self, interaction: discord.Interaction):
        """Edit config autopost yang sudah ada"""
        
        configs = await self.get_user_configs(interaction.user.id)
        
        if not configs:
            embed = discord.Embed(
                title="❌ **TIDAK ADA CONFIG**",
                description="Anda belum memiliki konfigurasi untuk diedit!",
                color=Config.COLORS['error']
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        # Jika hanya ada 1 config, langsung edit
        if len(configs) == 1:
            from cogs.modals.edit_modals import EditAutopostModal
            modal = EditAutopostModal(self.bot, configs[0])
            await interaction.response.send_modal(modal)
            return
        
        # Jika multiple configs, tampilkan pilihan
        embed = discord.Embed(
            title="📋 **PILIH CONFIG UNTUK DIEDIT**",
            description="Pilih konfigurasi yang ingin diedit:",
            color=Config.COLORS['info']
        )
        
        view = ConfigSelectView(self.bot, configs)
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    # 🔧 HELPER METHODS
    async def get_user_configs(self, user_id):
        """Dapatkan semua config autopost user - DIPERBAIKI"""
        try:
            conn = await self.bot.db.get_connection()
            async with conn.execute('''  
                SELECT uac.*, u.discord_id 
                FROM user_autopost_config uac
                JOIN users u ON uac.user_id = u.user_id
                WHERE u.discord_id = ?
                ORDER BY uac.created_at DESC
            ''', (user_id,)) as cursor:
                rows = await cursor.fetchall()
                if rows:
                    columns = [description[0] for description in cursor.description]
                    configs = []
                    for row in rows:
                        config_dict = dict(zip(columns, row))
                        # ✅ Pastikan message adalah string
                        if 'message' in config_dict and config_dict['message'] is not None:
                            config_dict['message'] = str(config_dict['message'])
                        else:
                            config_dict['message'] = "Tidak ada pesan"
                        configs.append(config_dict)
                    return configs
                return []
        except Exception as e:
            print(f"❌ Error getting user configs: {e}")
            return []

async def setup(bot):
    await bot.add_cog(SetupManager(bot))