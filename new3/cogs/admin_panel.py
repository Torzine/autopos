# cogs/admin_panel.py

import discord
from discord.ext import commands
from discord import app_commands
from config import Config
import datetime

# --- Modal untuk Mencari Pengguna ---
class FindUserModal(discord.ui.Modal, title="👤 Cari Pengguna"):
    user_id_input = discord.ui.TextInput(
        label="Masukkan ID Discord Pengguna",
        placeholder="Contoh: 1380895447702310992",
        required=True,
        style=discord.TextStyle.short
    )

    def __init__(self, bot):
        super().__init__()
        self.bot = bot

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            user_id = int(self.user_id_input.value)
        except ValueError:
            await interaction.followup.send("❌ ID Pengguna harus berupa angka.", ephemeral=True)
            return

        user_data = await self.bot.db.get_or_create_user(user_id, "")
        if not user_data:
            await interaction.followup.send("❌ Pengguna tidak ditemukan di database.", ephemeral=True)
            return

        subscription = await self.bot.db.get_user_subscription(user_id)
        
        # Ambil semua config autopost user
        setup_cog = self.bot.get_cog('SetupManager')
        autopost_configs = []
        if setup_cog:
            autopost_configs = await setup_cog.get_user_configs(user_id)

        try:
            discord_user = await self.bot.fetch_user(user_id)
            embed = discord.Embed(title=f"🔎 Detail Pengguna: {discord_user.name}", color=Config.COLORS['info'])
            embed.set_thumbnail(url=discord_user.display_avatar.url)
        except discord.NotFound:
            embed = discord.Embed(title=f"🔎 Detail Pengguna: (ID: {user_id})", color=Config.COLORS['info'])
            await interaction.followup.send("⚠️ Pengguna tidak ditemukan di Discord, hanya menampilkan data dari database.", ephemeral=True)


        # Informasi Dasar
        embed.add_field(name="👤 Info Dasar", value=f"**ID:** `{user_data['discord_id']}`\n**Role:** {user_data['role']}", inline=False)

        # Informasi Langganan
        if subscription:
            end_date = datetime.datetime.fromisoformat(subscription['end_date'])
            days_left = (end_date - datetime.datetime.now()).days
            status = "🟢 Aktif" if days_left > 0 else "🔴 Kadaluarsa"
            sub_info = f"**Status:** {status}\n**Berakhir pada:** {end_date.strftime('%d %B %Y')}\n**Sisa Hari:** {max(0, days_left)} hari"
        else:
            sub_info = "Tidak memiliki langganan aktif."
        embed.add_field(name="💎 Langganan", value=sub_info, inline=False)

        # Informasi Autopost
        if autopost_configs:
            config_texts = []
            for cfg in autopost_configs:
                channel = self.bot.get_channel(cfg['channel_id'])
                channel_name = f"#{channel.name}" if channel else f"ID: {cfg['channel_id']}"
                status = "🟢" if cfg['is_active'] else "🔴"
                config_texts.append(f"{status} **{channel_name}** | Interval: {cfg['interval']}±{cfg['variance']}m")
            embed.add_field(name=f"⚙️ Konfigurasi Autopost ({len(autopost_configs)})", value="\n".join(config_texts), inline=False)
        else:
            embed.add_field(name="⚙️ Konfigurasi Autopost", value="Tidak ada konfigurasi.", inline=False)

        await interaction.followup.send(embed=embed, ephemeral=True)

# --- Modal untuk Memberi Langganan ---
class GiveSubModal(discord.ui.Modal, title="💎 Beri Langganan Manual"):
    user_id_input = discord.ui.TextInput(
        label="Masukkan ID Discord Pengguna",
        placeholder="Contoh: 1380895447702310992",
        required=True
    )
    plan_type_input = discord.ui.TextInput(
        label="Jenis Paket",
        placeholder="Contoh: 1 bulan, 3 bulan, 5 bulan",
        required=True
    )
    
    def __init__(self, bot):
        super().__init__()
        self.bot = bot

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            user_id = int(self.user_id_input.value)
            plan_type = self.plan_type_input.value.lower()

            if plan_type not in Config.PLANS:
                valid_plans = ", ".join(Config.PLANS.keys())
                await interaction.followup.send(f"❌ Jenis paket tidak valid. Pilihan: `{valid_plans}`", ephemeral=True)
                return

            plan_data = Config.PLANS[plan_type]
            result = await self.bot.db.renew_subscription(user_id, plan_type, plan_data['price'], plan_data['days'])

            if result['success']:
                discord_user = await self.bot.fetch_user(user_id)
                embed = discord.Embed(title="✅ Langganan Diberikan", color=Config.COLORS['success'])
                embed.description = f"Berhasil memberikan langganan kepada **{discord_user.name}** (`{user_id}`)."
                embed.add_field(name="Durasi", value=f"{plan_data['days']} hari")
                embed.add_field(name="Berlaku Hingga", value=result['new_end_date'].strftime('%d %B %Y'))
                await interaction.followup.send(embed=embed, ephemeral=True)
                
                try:
                    user_embed = discord.Embed(title="🎉 Anda Mendapat Langganan!", color=Config.COLORS['premium'], description=f"Seorang admin telah memberikan Anda langganan untuk **{plan_data['days']} hari**.")
                    await discord_user.send(embed=user_embed)
                except discord.Forbidden:
                    await interaction.followup.send("⚠️ Gagal mengirim notifikasi DM ke pengguna.", ephemeral=True)

            else:
                await interaction.followup.send(f"❌ Gagal memberikan langganan: {result['error']}", ephemeral=True)

        except ValueError:
            await interaction.followup.send("❌ ID Pengguna harus berupa angka.", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ Terjadi error tak terduga: {e}", ephemeral=True)

# Fungsi untuk mengecek apakah pengguna adalah admin
async def is_admin_check(interaction: discord.Interaction) -> bool:
    is_owner = await interaction.client.is_owner(interaction.user)
    is_admin_in_db = await interaction.client.db.is_admin(interaction.user.id)
    return is_owner or is_admin_in_db

class AdminPanelView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=300)
        self.bot = bot

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if not await is_admin_check(interaction):
            await interaction.response.send_message("❌ Anda tidak memiliki izin untuk menggunakan tombol ini.", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="👤 Cari Pengguna", style=discord.ButtonStyle.primary, emoji="👤")
    async def find_user_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = FindUserModal(self.bot)
        await interaction.response.send_modal(modal)

    @discord.ui.button(label="💎 Beri Langganan", style=discord.ButtonStyle.success, emoji="💎")
    async def give_subscription_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = GiveSubModal(self.bot)
        await interaction.response.send_modal(modal)

    @discord.ui.button(label="⚙️ Lihat Thread Aktif", style=discord.ButtonStyle.secondary, emoji="⚙️")
    async def view_threads_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        autopost_manager = self.bot.get_cog('AutopostManager')
        if not autopost_manager or not autopost_manager.active_posts:
            return await interaction.response.send_message("Tidak ada thread autopost yang sedang aktif.", ephemeral=True)

        active_threads = len(autopost_manager.active_posts)
        embed = discord.Embed(title="⚙️ Thread Autopost Aktif", color=Config.COLORS['info'])
        embed.description = f"Saat ini ada **{active_threads}** proses autopost yang berjalan."
        
        thread_list = []
        for config_id, (thread, _) in list(autopost_manager.active_posts.items()):
            status = "Aktif" if thread.is_alive() else "Mati"
            thread_list.append(f"`Config ID: {config_id}` - Status: **{status}**")
        
        embed.add_field(name="Daftar Thread", value="\n".join(thread_list) or "Tidak ada.")
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

class AdminPanel(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="adminpanel", description="Buka panel kontrol admin.")
    @app_commands.check(is_admin_check)
    async def admin_panel(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

        conn = await self.bot.db.get_connection()
        async with conn.execute("SELECT COUNT(*) FROM users") as c:
            total_users = (await c.fetchone())[0]
        async with conn.execute("SELECT COUNT(*) FROM subscriptions WHERE status='active'") as c:
            active_subs = (await c.fetchone())[0]
        pending_tickets = await self.bot.db.get_pending_tickets()

        autopost_manager = self.bot.get_cog('AutopostManager')
        active_threads = len(autopost_manager.active_posts) if autopost_manager else 0

        embed = discord.Embed(
            title="👑 Panel Kontrol Admin",
            description="Ringkasan status bot saat ini.",
            color=Config.COLORS['premium']
        )
        uptime = str(datetime.datetime.now() - self.bot.launch_time).split('.')[0]
        embed.set_footer(text=f"Bot Uptime: {uptime}")
        embed.add_field(name="📊 Statistik", value=f"**Pengguna:** {total_users}\n**Langganan Aktif:** {active_subs}", inline=True)
        embed.add_field(name="⚙️ Sistem", value=f"**Thread Aktif:** {active_threads}", inline=True)
        embed.add_field(name="🎫 Tiket", value=f"**Menunggu Persetujuan:** {len(pending_tickets)}", inline=True)

        view = AdminPanelView(self.bot)
        await interaction.followup.send(embed=embed, view=view)

    @admin_panel.error
    async def on_admin_panel_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        if isinstance(error, app_commands.CheckFailure):
            await interaction.response.send_message("❌ Anda tidak memiliki izin untuk menggunakan perintah ini.", ephemeral=True)
        else:
            await interaction.response.send_message(f"Terjadi error: {error}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(AdminPanel(bot))