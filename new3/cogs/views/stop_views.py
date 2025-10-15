import discord
from config import Config

class StopOptionsView(discord.ui.View):
    def __init__(self, bot, user_id, configs):
        super().__init__(timeout=120)
        self.bot = bot
        self.user_id = user_id
        self.configs = configs
    
    @discord.ui.button(label="🛑 Stop All", style=discord.ButtonStyle.danger, emoji="🛑")
    async def stop_all_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Hentikan semua autopost"""
        try:
            manager = self.bot.get_cog('AutopostManager')
            if not manager:
                await interaction.response.send_message("❌ Autopost manager tidak tersedia", ephemeral=True)
                return
            
            success = await manager.stop_all_user_autoposts(self.user_id)
            
            if success:
                embed = discord.Embed(
                    title="🛑 **SEMUA AUTOPOST DIHENTIKAN**",
                    description="Semua config autopost Anda telah dihentikan!",
                    color=Config.COLORS['warning']
                )
                embed.add_field(
                    name="📊 Config yang Dihentikan",
                    value=f"Total: {len(self.configs)} config",
                    inline=False
                )
            else:
                embed = discord.Embed(
                    title="❌ **GAGAL MENGHEMTIKAN**",
                    description="Gagal menghentikan autopost. Coba lagi nanti.",
                    color=Config.COLORS['error']
                )
            
            # Nonaktifkan button setelah diklik
            for item in self.children:
                item.disabled = True
            
            await interaction.response.edit_message(embed=embed, view=self)
            
        except Exception as e:
            error_embed = discord.Embed(
                title="❌ **ERROR**",
                description=f"Terjadi error: {str(e)}",
                color=Config.COLORS['error']
            )
            await interaction.response.edit_message(embed=error_embed, view=None)
    
    @discord.ui.button(label="🔴 Stop Pilihan", style=discord.ButtonStyle.danger, emoji="🔴")
    async def stop_select_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Hentikan config tertentu"""
        embed = discord.Embed(
            title="🔴 **HENTIKAN CONFIG TERTENTU**",
            description="Pilih config yang ingin dihentikan:",
            color=Config.COLORS['warning']
        )
        view = StopConfigSelectView(self.bot, self.user_id, self.configs)
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
    
    @discord.ui.button(label="❌ Batal", style=discord.ButtonStyle.secondary, emoji="❌")
    async def cancel_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Batalkan penghentian"""
        embed = discord.Embed(
            title="❌ **DIBATALKAN**",
            description="Penghentian autopost dibatalkan.",
            color=Config.COLORS['info']
        )
        await interaction.response.edit_message(embed=embed, view=None)

class StopConfigSelectView(discord.ui.View):
    def __init__(self, bot, user_id, configs):
        super().__init__(timeout=120)
        self.bot = bot
        self.user_id = user_id
        self.configs = configs
        self.add_item(StopConfigSelectDropdown(configs))

class StopConfigSelectDropdown(discord.ui.Select):
    def __init__(self, configs):
        options = []
        for config in configs:
            status = "🟢" if config.get('is_active') else "🔴"
            option = discord.SelectOption(
                label=f"Channel {config['channel_id']}",
                description=f"Interval: {config['interval']}±{config['variance']}m - {status}",
                value=str(config['config_id'])
            )
            options.append(option)
        
        super().__init__(
            placeholder="Pilih config untuk dihentikan...",
            options=options,
            min_values=1,
            max_values=len(options)  # Bisa pilih multiple
        )
    
    async def callback(self, interaction: discord.Interaction):
        try:
            manager = self.view.bot.get_cog('AutopostManager')
            if not manager:
                await interaction.response.send_message("❌ Autopost manager tidak tersedia", ephemeral=True)
                return
            
            stopped_configs = []
            failed_configs = []
            
            for config_id_str in self.values:
                config_id = int(config_id_str)
                success = await manager.stop_autopost_by_config_id(config_id)
                
                # Cari info config untuk ditampilkan
                config_info = next((c for c in self.view.configs if c['config_id'] == config_id), None)
                if config_info:
                    if success:
                        stopped_configs.append(f"<#{config_info['channel_id']}>")
                    else:
                        failed_configs.append(f"<#{config_info['channel_id']}>")
            
            # Buat embed hasil
            embed = discord.Embed(
                title="🔴 **HASIL PENGHEMTIAN**",
                color=Config.COLORS['warning']
            )
            
            if stopped_configs:
                embed.add_field(
                    name="✅ Berhasil Dihentikan",
                    value="\n".join(stopped_configs),
                    inline=False
                )
            
            if failed_configs:
                embed.add_field(
                    name="❌ Gagal Dihentikan",
                    value="\n".join(failed_configs),
                    inline=False
                )
            
            if not stopped_configs and not failed_configs:
                embed.description = "Tidak ada config yang dipilih."
            
            await interaction.response.edit_message(embed=embed, view=None)
            
        except Exception as e:
            error_embed = discord.Embed(
                title="❌ **ERROR**",
                description=f"Terjadi error: {str(e)}",
                color=Config.COLORS['error']
            )
            await interaction.response.edit_message(embed=error_embed, view=None)

class StopSingleConfigView(discord.ui.View):
    def __init__(self, bot, user_id, config):
        super().__init__(timeout=60)
        self.bot = bot
        self.user_id = user_id
        self.config = config
    
    @discord.ui.button(label="✅ Ya, Hentikan", style=discord.ButtonStyle.danger)
    async def confirm_stop(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Konfirmasi hentikan config"""
        try:
            manager = self.bot.get_cog('AutopostManager')
            if not manager:
                await interaction.response.send_message("❌ Autopost manager tidak tersedia", ephemeral=True)
                return
            
            success = await manager.stop_autopost_by_config_id(self.config['config_id'])
            
            if success:
                embed = discord.Embed(
                    title="🛑 **AUTOPOST DIHENTIKAN**",
                    description=f"Autopost untuk channel <#{self.config['channel_id']}> telah dihentikan!",
                    color=Config.COLORS['warning']
                )
            else:
                embed = discord.Embed(
                    title="❌ **GAGAL MENGHEMTIKAN**",
                    description="Gagal menghentikan autopost. Coba lagi nanti.",
                    color=Config.COLORS['error']
                )
            
            # Nonaktifkan button
            for item in self.children:
                item.disabled = True
            
            await interaction.response.edit_message(embed=embed, view=self)
            
        except Exception as e:
            error_embed = discord.Embed(
                title="❌ **ERROR**",
                description=f"Terjadi error: {str(e)}",
                color=Config.COLORS['error']
            )
            await interaction.response.edit_message(embed=error_embed, view=None)
    
    @discord.ui.button(label="❌ Batal", style=discord.ButtonStyle.secondary)
    async def cancel_stop(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Batalkan penghentian"""
        embed = discord.Embed(
            title="❌ **DIBATALKAN**",
            description="Penghentian autopost dibatalkan.",
            color=Config.COLORS['info']
        )
        await interaction.response.edit_message(embed=embed, view=None)