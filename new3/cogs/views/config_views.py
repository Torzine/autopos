# cogs/views/config_views.py

import discord
from config import Config
from cogs.modals.edit_modals import EditAutopostModal

class ConfigSelectView(discord.ui.View):
    def __init__(self, bot, configs):
        super().__init__(timeout=120)
        self.bot = bot
        self.configs = configs
        # --- PERBAIKAN: Berikan akses 'bot' ke dropdown ---
        self.add_item(ConfigSelectDropdown(bot, configs))

class ConfigSelectDropdown(discord.ui.Select):
    # --- PERBAIKAN: Terima objek 'bot' ---
    def __init__(self, bot, configs):
        options = []
        for config in configs:
            status = "🟢" if config.get('is_active') else "🔴"
            
            # --- PERBAIKAN: Dapatkan nama channel ---
            channel_id = config['channel_id']
            channel = bot.get_channel(channel_id)
            channel_name = f"#{channel.name}" if channel else f"ID: {channel_id} (Tidak Ditemukan)"
            # --- AKHIR PERBAIKAN ---

            option = discord.SelectOption(
                label=f"Channel: {channel_name}", # Menggunakan nama channel
                description=f"Interval: {config['interval']}±{config['variance']}m - {status}",
                value=str(config['config_id'])
            )
            options.append(option)
        
        super().__init__(
            placeholder="Pilih config untuk diedit...",
            options=options,
            min_values=1,
            max_values=1
        )
    
    async def callback(self, interaction: discord.Interaction):
        config_id = int(self.values[0])
        selected_config = next((c for c in self.view.configs if c['config_id'] == config_id), None)
        
        if selected_config:
            modal = EditAutopostModal(self.view.bot, selected_config)
            await interaction.response.send_modal(modal)
        else:
            await interaction.response.send_message("❌ Config tidak ditemukan!", ephemeral=True)

class ConfirmDeleteView(discord.ui.View):
    def __init__(self, bot, config):
        super().__init__(timeout=60)
        self.bot = bot
        self.config = config
    
    @discord.ui.button(label="✅ Ya, Hapus", style=discord.ButtonStyle.danger)
    async def confirm_delete(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            conn = await self.bot.db.get_connection()
            await conn.execute(
                "DELETE FROM user_autopost_config WHERE config_id = ?",
                (self.config['config_id'],)
            )
            await conn.commit()
            
            embed = discord.Embed(
                title="✅ **CONFIG DIHAPUS**",
                description=f"Config untuk channel <#{self.config['channel_id']}> berhasil dihapus!",
                color=Config.COLORS['success']
            )
            
            for item in self.children:
                item.disabled = True
            
            await interaction.response.edit_message(embed=embed, view=self)
            
        except Exception as e:
            error_embed = discord.Embed(
                title="❌ **GAGAL MENGHAPUS**",
                description=f"Terjadi error: {str(e)}",
                color=Config.COLORS['error']
            )
            await interaction.response.edit_message(embed=error_embed, view=None)
    
    @discord.ui.button(label="❌ Batal", style=discord.ButtonStyle.secondary)
    async def cancel_delete(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = discord.Embed(
            title="❌ **PENGHAPUSAN DIBATALKAN**",
            description="Config tidak dihapus.",
            color=Config.COLORS['warning']
        )
        await interaction.response.edit_message(embed=embed, view=None)

class DeleteConfigView(discord.ui.View):
    def __init__(self, bot, configs):
        super().__init__(timeout=120)
        self.bot = bot
        self.configs = configs
        # --- PERBAIKAN: Berikan akses 'bot' ke dropdown ---
        self.add_item(DeleteConfigDropdown(bot, configs))

class DeleteConfigDropdown(discord.ui.Select):
    # --- PERBAIKAN: Terima objek 'bot' ---
    def __init__(self, bot, configs):
        options = []
        for config in configs:
            # --- PERBAIKAN: Dapatkan nama channel ---
            channel_id = config['channel_id']
            channel = bot.get_channel(channel_id)
            channel_name = f"#{channel.name}" if channel else f"ID: {channel_id} (Tidak Ditemukan)"
            # --- AKHIR PERBAIKAN ---

            option = discord.SelectOption(
                label=f"Channel: {channel_name}", # Menggunakan nama channel
                description=f"Interval: {config['interval']}±{config['variance']}m",
                value=str(config['config_id'])
            )
            options.append(option)
        
        super().__init__(
            placeholder="Pilih config untuk dihapus...",
            options=options,
            min_values=1,
            max_values=1
        )
    
    async def callback(self, interaction: discord.Interaction):
        config_id = int(self.values[0])
        selected_config = next((c for c in self.view.configs if c['config_id'] == config_id), None)
        
        if selected_config:
            embed = discord.Embed(
                title="🗑️ **KONFIRMASI HAPUS**",
                description=f"Apakah Anda yakin ingin menghapus config untuk channel <#{selected_config['channel_id']}>?",
                color=Config.COLORS['warning']
            )
            view = ConfirmDeleteView(self.view.bot, selected_config)
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
        else:
            await interaction.response.send_message("❌ Config tidak ditemukan!", ephemeral=True)