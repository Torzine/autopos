import discord
from config import Config
import aiohttp

class AutopostSetupModal(discord.ui.Modal, title='🔧 Setup Autopost Baru'):
    def __init__(self, bot):
        super().__init__()
        self.bot = bot
        
        self.user_token = discord.ui.TextInput(
            label='User Token Discord',
            placeholder='Token dari akun Discord Anda...',
            style=discord.TextStyle.short,
            required=True,
            max_length=200
        )
        
        self.channel_id = discord.ui.TextInput(
            label='Channel ID Target',
            placeholder='123456789012345678',
            style=discord.TextStyle.short,
            required=True,
            max_length=20
        )
        
        self.message = discord.ui.TextInput(
            label='Pesan Autopost',
            placeholder='Halo! Ini adalah pesan autopost...',
            style=discord.TextStyle.paragraph,
            required=True,
            max_length=2000
        )
        
        self.interval = discord.ui.TextInput(
            label='Interval (menit)',
            placeholder='60',
            default='60',
            style=discord.TextStyle.short,
            required=True,
            max_length=4
        )
        
        self.variance = discord.ui.TextInput(
            label='Variance Random (menit)',
            placeholder='10',
            default='10',
            style=discord.TextStyle.short,
            required=True,
            max_length=3
        )
        
        self.add_item(self.user_token)
        self.add_item(self.channel_id)
        self.add_item(self.message)
        self.add_item(self.interval)
        self.add_item(self.variance)

    async def on_submit(self, interaction: discord.Interaction):
        try:
            channel_id = int(self.channel_id.value)
            interval = int(self.interval.value)
            variance = int(self.variance.value)
            
            # ✅ PERBAIKAN: Validasi yang lebih ketat
            if interval <= 0:
                await interaction.response.send_message("❌ Interval harus lebih dari 0 menit!", ephemeral=True)
                return
            
            if interval < 1:
                await interaction.response.send_message("❌ Interval minimal 1 menit!", ephemeral=True)
                return
                
            if variance < 0:
                await interaction.response.send_message("❌ Variance tidak boleh negatif!", ephemeral=True)
                return
                
            if variance > interval * 0.5:
                await interaction.response.send_message("❌ Variance maksimal 50% dari interval!", ephemeral=True)
                return
            
            # Verifikasi token dan cek slowmode
            embed = discord.Embed(
                title="🔐 **VERIFIKASI TOKEN & SLOWMODE**",
                description="Memverifikasi user token dan mengecek slowmode channel...",
                color=Config.COLORS['warning']
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
            # Verifikasi token
            is_valid = await self.verify_user_token(self.user_token.value, channel_id)
            
            if not is_valid:
                error_embed = discord.Embed(
                    title="❌ **TOKEN TIDAK VALID**",
                    description="User token tidak valid atau tidak memiliki akses ke channel!",
                    color=Config.COLORS['error']
                )
                await interaction.edit_original_response(embed=error_embed)
                return
            
            # Cek slowmode
            slowmode_warning = await self.check_slowmode_warning(
                self.user_token.value, 
                channel_id, 
                interval
            )
            
            # ✅ BUAT CONFIG BARU (TIDAK HAPUS YANG LAMA)
            success = await self.create_autopost_config(
                interaction.user.id,
                self.user_token.value,
                channel_id,
                self.message.value,
                interval,
                variance
            )
            
            if success:
                success_embed = discord.Embed(
                    title="✅ **SETUP BERHASIL**",
                    description="Autopost dengan user token telah dikonfigurasi!",
                    color=Config.COLORS['success']
                )
                success_embed.add_field(name="📺 Channel", value=f"<#{channel_id}>", inline=True)
                success_embed.add_field(name="⏰ Interval", value=f"{interval}±{variance}m", inline=True)
                
                if slowmode_warning:
                    success_embed.add_field(
                        name="⚠️ **PERINGATAN SLOWMODE**",
                        value=slowmode_warning,
                        inline=False
                    )
                    
                # Tampilkan info multiple configs
                from cogs.setup import SetupManager
                setup_cog = self.bot.get_cog('SetupManager')
                if setup_cog:
                    configs = await setup_cog.get_user_configs(interaction.user.id)
                    if len(configs) > 1:
                        success_embed.add_field(
                            name="📋 **MULTIPLE CONFIGS**",
                            value=f"Anda memiliki {len(configs)} konfigurasi. Gunakan dropdown untuk memilih saat edit.",
                            inline=False
                        )
            else:
                success_embed = discord.Embed(
                    title="❌ **GAGAL SETUP**",
                    description="Terjadi error saat menyimpan konfigurasi.",
                    color=Config.COLORS['error']
                )
            
            await interaction.edit_original_response(embed=success_embed)
            
        except Exception as e:
            error_embed = discord.Embed(
                title="❌ **ERROR**",
                description=f"Terjadi error: {str(e)}",
                color=Config.COLORS['error']
            )
            await interaction.edit_original_response(embed=error_embed)

    async def check_slowmode_warning(self, user_token, channel_id, interval):
        """Cek dan beri warning jika ada slowmode - DIPERBAIKI"""
        try:
            from cogs.autopost_manager import AutopostManager
            manager = self.bot.get_cog('AutopostManager')
            if manager:
                slowmode_seconds = await manager.detect_channel_slowmode(user_token, channel_id)
                slowmode_minutes = slowmode_seconds / 60
                
                if slowmode_seconds > 0:
                    # PERBAIKAN: Gunakan < bukan <=
                    if interval < slowmode_minutes:
                        return f"❌ **INTERVAL TERLALU PENDEK!**\nChannel memiliki slowmode **{slowmode_minutes} menit**. Interval Anda ({interval}m) harus lebih besar dari slowmode."
                    elif interval == slowmode_minutes:
                        return f"⚠️ **INTERVAL TEPAT SAMA DENGAN SLOWMODE!**\nChannel memiliki slowmode **{slowmode_minutes} menit**. Interval Anda ({interval}m) mungkin menyebabkan masalah karena sistem akan mencoba mengirim tepat ketika slowmode masih aktif. Disarankan set interval lebih besar."
                    else:
                        return f"✅ **INTERVAL AMAN**\nChannel memiliki slowmode **{slowmode_minutes} menit**. Interval Anda ({interval}m) sudah aman."
        except:
            pass
        
        return None

    async def verify_user_token(self, user_token, channel_id):
            """Verifikasi user token dengan lebih efisien"""
            try:
                # Panggil fungsi verifikasi dari AutopostManager yang sudah ada
                manager = self.bot.get_cog('AutopostManager')
                if manager:
                    return await manager.verify_token_still_valid(user_token, channel_id)
                return False # Fallback jika manager tidak ditemukan
            except:
                return False

    async def create_autopost_config(self, discord_id, user_token, channel_id, message, interval, variance):
        """Buat config autopost baru - DIPERBAIKI (TIDAK HAPUS YANG LAMA)"""
        try:
            # Dapatkan/create user
            user = await self.bot.db.get_or_create_user(discord_id, "")
            if not user:
                return False
            
            encrypted_token = self.bot.db._encrypt(user_token)
            
            conn = await self.bot.db.get_connection()
            
            await conn.execute('''
                INSERT INTO user_autopost_config 
                (user_id, user_token, channel_id, message, interval, variance, is_active)
                VALUES (?, ?, ?, ?, ?, ?, TRUE)
            ''', (user['user_id'], encrypted_token, channel_id, message, interval, variance)) # <-- Gunakan encrypted_token
            
            await conn.commit()
            return True
            
        except Exception as e:
            print(f"❌ Error creating autopost config: {e}")
            return False