import discord
from config import Config
import aiohttp

class EditAutopostModal(discord.ui.Modal, title='✏️ Edit Konfigurasi Autopost'):
    def __init__(self, bot, config):
        super().__init__()
        self.bot = bot
        self.config = config
        
        # Pre-fill fields dengan nilai existing
        self.user_token = discord.ui.TextInput(
            label='User Token Discord',
            placeholder='Token dari akun Discord Anda...',
            default=config['user_token'],
            style=discord.TextStyle.short,
            required=True,
            max_length=200
        )
        
        self.channel_id = discord.ui.TextInput(
            label='Channel ID Target',
            placeholder='123456789012345678',
            default=str(config['channel_id']),
            style=discord.TextStyle.short,
            required=True,
            max_length=20
        )
        
        self.message = discord.ui.TextInput(
            label='Pesan Autopost',
            placeholder='Halo! Ini adalah pesan autopost...',
            default=config['message'],
            style=discord.TextStyle.paragraph,
            required=True,
            max_length=2000
        )
        
        self.interval = discord.ui.TextInput(
            label='Interval (menit)',
            placeholder='60',
            default=str(config['interval']),
            style=discord.TextStyle.short,
            required=True,
            max_length=4
        )
        
        self.variance = discord.ui.TextInput(
            label='Variance Random (menit)',
            placeholder='10',
            default=str(config['variance']),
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
            
            if interval <= 0:
                await interaction.response.send_message("❌ Interval harus lebih dari 0 menit!", ephemeral=True)
                return
            
            if variance < 0:
                await interaction.response.send_message("❌ Variance tidak boleh negatif!", ephemeral=True)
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
            
            # **CEK SLOWMODE DENGAN LOGIKA YANG BENAR**
            slowmode_warning = await self.check_slowmode_warning(
                self.user_token.value, 
                channel_id, 
                interval
            )
            
            # Simpan ke database
            success = await self.update_autopost_config(
                self.config['config_id'],
                self.user_token.value,
                channel_id,
                self.message.value,
                interval,
                variance
            )
            
            if success:
                success_embed = discord.Embed(
                    title="✅ **EDIT BERHASIL**",
                    description="Konfigurasi autopost berhasil diperbarui!",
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
            else:
                success_embed = discord.Embed(
                    title="❌ **GAGAL EDIT**",
                    description="Terjadi error saat memperbarui konfigurasi.",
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
        """Cek dan beri warning jika ada slowmode - LOGIKA DIPERBAIKI"""
        try:
            from cogs.autopost_manager import AutopostManager
            manager = self.bot.get_cog('AutopostManager')
            if manager:
                slowmode_seconds = await manager.detect_channel_slowmode(user_token, channel_id)
                
                if slowmode_seconds > 0:
                    slowmode_minutes = slowmode_seconds / 60
                    interval_seconds = interval * 60
                    
                    # **LOGIKA YANG BENAR:**
                    # Minimal interval aman = slowmode + 30 detik buffer
                    required_min_seconds = slowmode_seconds + 30
                    required_min_minutes = required_min_seconds / 60
                    
                    if interval_seconds < required_min_seconds:
                        return f"❌ **INTERVAL TERLALU PENDEK!**\n" \
                               f"• Slowmode channel: **{slowmode_minutes:.1f} menit**\n" \
                               f"• Interval Anda: **{interval} menit**\n" \
                               f"• Minimal yang aman: **{required_min_minutes:.1f} menit**\n" \
                               f"• **Sistem akan menyesuaikan otomatis**"
                    
                    elif interval_seconds == required_min_seconds:
                        return f"⚠️ **INTERVAL TEPAT MINIMAL!**\n" \
                               f"• Slowmode channel: **{slowmode_minutes:.1f} menit**\n" \
                               f"• Interval Anda: **{interval} menit**\n" \
                               f"• Status: **Tepat di batas minimal**"
                    
                    else:
                        margin = interval_seconds - required_min_seconds
                        return f"✅ **INTERVAL AMAN**\n" \
                               f"• Slowmode channel: **{slowmode_minutes:.1f} menit**\n" \
                               f"• Interval Anda: **{interval} menit**\n" \
                               f"• Margin safety: **{margin:.0f} detik**"
        
        except Exception as e:
            print(f"❌ Error checking slowmode: {e}")
        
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

    async def update_autopost_config(self, config_id, user_token, channel_id, message, interval, variance):
            """Update config di database"""
            try:
                # ---> TAMBAHKAN BARIS INI UNTUK ENKRIPSI <---
                encrypted_token = self.bot.db._encrypt(user_token)

                conn = await self.bot.db.get_connection()
                await conn.execute('''
                    UPDATE user_autopost_config 
                    SET user_token = ?, channel_id = ?, message = ?, interval = ?, variance = ?
                    WHERE config_id = ?
                ''', (encrypted_token, channel_id, message, interval, variance, config_id)) # <-- Gunakan encrypted_token
                await conn.commit()
                return True
            except Exception as e:
                print(f"❌ Error updating config: {e}")
                return False