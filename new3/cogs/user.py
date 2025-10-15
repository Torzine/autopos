# cogs/user.py

import discord
from discord.ext import commands
from discord import app_commands
from config import Config
import datetime

class UserCommands(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        
    @app_commands.command(name="status", description="Lihat status subscription dan akun Anda")
    @app_commands.allowed_contexts(guilds=True, dms=True)
    @app_commands.allowed_installs(guilds=True, users=True)
    async def status_slash(self, interaction: discord.Interaction):
        """Lihat status lengkap akun user"""
        try:
            discord_id = interaction.user.id
            await self.bot.db.update_user_login(discord_id)
            
            user_data = await self.bot.db.get_or_create_user(discord_id, str(interaction.user))
            subscription = await self.bot.db.get_user_subscription(discord_id)
            autopost_config = await self.bot.db.get_autopost_config(discord_id)
            
            embed = discord.Embed(
                title="📊 **STATUS AKUN ANDA**",
                description="Informasi lengkap tentang subscription dan konfigurasi autopost",
                color=Config.COLORS['info']
            )
            embed.set_thumbnail(url=interaction.user.display_avatar.url)
            
            embed.add_field(
                name="👤 **INFORMASI USER**",
                value=f"**Username:** {interaction.user.display_name}\n"
                      f"**ID:** `{discord_id}`\n"
                      f"**Role:** {user_data.get('role', 'user')}",
                inline=False
            )
            
            if subscription:
                try:
                    end_date = datetime.datetime.fromisoformat(subscription['end_date'])
                    days_left = (end_date - datetime.datetime.now()).days
                    status_emoji = "🟢" if days_left > 0 else "🔴"
                    status_text = "AKTIF" if days_left > 0 else "KADALUARSA"
                    
                    # --- PERUBAHAN DI SINI: Baris "Paket" dihapus ---
                    embed.add_field(
                        name=f"{status_emoji} **STATUS SUBSCRIPTION**",
                        value=f"**Sisa Hari:** {max(0, days_left)} hari\n"
                              f"**Aktif Sampai:** {end_date.strftime('%d/%m/%Y')}\n"
                              f"**Status:** {status_text}",
                        inline=False
                    )
                except Exception as e:
                    print(f"❌ Error parsing subscription: {e}")
                    embed.add_field(name="❌ **ERROR SUBSCRIPTION**", value="Terjadi error saat memproses data subscription", inline=False)
            else:
                embed.add_field(
                    name="🔴 **STATUS SUBSCRIPTION**",
                    value="Anda belum memiliki subscription aktif.\n"
                          "Gunakan `/beli` untuk berlangganan!",
                    inline=False
                )
            
            if autopost_config:
                try:
                    channel_id = autopost_config.get('channel_id', 0)
                    channel_name = f"<#{channel_id}>" if interaction.guild and interaction.guild.get_channel(channel_id) else f"Channel ID: {channel_id}"
                    is_active = autopost_config.get('is_active', False)
                    interval = autopost_config.get('interval', 0)
                    variance = autopost_config.get('variance', 0)
                    message = str(autopost_config.get('message', 'Tidak ada pesan'))
                    message_preview = message[:100] + "..." if len(message) > 100 else message
                    status_emoji = "🟢" if is_active else "⏸️"
                    status_text = "AKTIF" if is_active else "PAUSED"
                    
                    embed.add_field(
                        name=f"{status_emoji} **KONFIGURASI AUTOPOST**",
                        value=f"**Channel:** {channel_name}\n"
                              f"**Interval:** {interval} ± {variance} menit\n"
                              f"**Status:** {status_text}\n"
                              f"**Pesan:** ```{message_preview}```",
                        inline=False
                    )
                except Exception as e:
                    print(f"❌ Error parsing autopost config: {e}")
                    embed.add_field(name="❌ **ERROR AUTOPOST CONFIG**", value="Terjadi error saat memproses konfigurasi autopost", inline=False)
            else:
                embed.add_field(
                    name="⚙️ **KONFIGURASI AUTOPOST**",
                    value="Anda belum setup autopost.\n"
                          "Gunakan `/setup` untuk konfigurasi!",
                    inline=False
                )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            print(f"❌ Critical error in status command: {e}")
            error_embed = discord.Embed(title="❌ **ERROR SYSTEM**", description="Terjadi error sistem saat memproses status.", color=Config.COLORS['error'])
            await interaction.response.send_message(embed=error_embed, ephemeral=True)
        
    
    @app_commands.command(name="profile", description="Lihat profile sederhana Anda")
    @app_commands.allowed_contexts(guilds=True, dms=True)
    @app_commands.allowed_installs(guilds=True, users=True)
    async def profile_slash(self, interaction: discord.Interaction):
        discord_id = interaction.user.id
        user_data = await self.bot.db.get_or_create_user(discord_id, str(interaction.user))
        
        embed = discord.Embed(
            title=f"👤 **PROFILE {interaction.user.display_name}**",
            color=interaction.user.accent_color or Config.COLORS['info']
        )
        embed.set_thumbnail(url=interaction.user.display_avatar.url)
        
        info_value = f"**Username:** {interaction.user}\n**ID:** `{discord_id}`"
        if interaction.guild:
            join_date = interaction.user.joined_at.strftime('%d/%m/%Y') if interaction.user.joined_at else "Unknown"
            info_value += f"\n**Server:** {interaction.guild.name}\n**Join Server:** {join_date}"
        else:
            info_value += "\n**Mode:** Direct Message"
        embed.add_field(name="📝 **Informasi Discord**", value=info_value, inline=False)
        
        embed.add_field(
            name="💾 **Informasi Database**",
            value=f"**Role:** {user_data['role']}\n"
                  f"**Dibuat:** {user_data['created_at'][:10]}\n"
                  f"**Login Terakhir:** {user_data['last_login'][:19] if user_data['last_login'] else 'Belum'}",
            inline=False
        )
        
        subscription = await self.bot.db.get_user_subscription(discord_id)
        if subscription:
            end_date = datetime.datetime.fromisoformat(subscription['end_date'])
            days_left = (end_date - datetime.datetime.now()).days
            
            # --- PERUBAHAN DI SINI: Baris "Paket" dihapus ---
            embed.add_field(
                name="💎 **Status Membership**",
                value=f"**Sisa Hari:** {max(0, days_left)} hari\n"
                      f"**Harga:** Rp {subscription['price']:,}",
                inline=False
            )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
        
    @commands.Cog.listener()
    async def on_command_error(self, ctx, error):
        if isinstance(error, commands.NotOwner):
            await ctx.send("❌ Hanya owner yang bisa pakai command ini bro.")
        elif isinstance(error, commands.MissingRequiredArgument):
            await ctx.send(f"❌ Argument kurang: {error.param}")
        elif isinstance(error, commands.CommandInvokeError):
            await ctx.send(f"❌ Terjadi error saat menjalankan command: {error.original}")
        else:
            await ctx.send(f"❌ Terjadi error: {str(error)}")
            raise error

async def setup(bot):
    await bot.add_cog(UserCommands(bot))