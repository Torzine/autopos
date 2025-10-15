import discord
from config import Config
from cogs.modals.setup_modals import AutopostSetupModal
from cogs.modals.edit_modals import EditAutopostModal

class ManagerView(discord.ui.View):
    def __init__(self, bot, user_id, configs):
        super().__init__(timeout=180)
        self.bot = bot
        self.user_id = user_id
        self.configs = configs
        self.has_config = len(configs) > 0
    
    # 🆕 BUTTON: Setup Autopost Baru
    @discord.ui.button(label="🆕 Setup Baru", style=discord.ButtonStyle.primary, emoji="🆕")
    async def setup_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Buka modal setup autopost baru"""
        modal = AutopostSetupModal(self.bot)
        await interaction.response.send_modal(modal)
    
    # 📊 BUTTON: Status Autopost - DIPERBAIKI (HANYA SATU RESPONSE)
    @discord.ui.button(label="📊 Status", style=discord.ButtonStyle.secondary, emoji="📊")
    async def status_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Tampilkan status autopost - DIPERBAIKI"""
        if not self.has_config:
            await interaction.response.send_message("❌ Anda belum memiliki config autopost!", ephemeral=True)
            return
        
        # Gunakan defer untuk menghindari duplikasi
        await interaction.response.defer(ephemeral=True)
        await self.show_autopost_status(interaction)
    
    # ▶️ BUTTON: Start Autopost - DIPERBAIKI
    @discord.ui.button(label="▶️ Start", style=discord.ButtonStyle.success, emoji="▶️")
    async def start_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Mulai autopost"""
        if not self.has_config:
            await interaction.response.send_message("❌ Anda belum memiliki config autopost!", ephemeral=True)
            return
        
        success = await self.start_user_autopost(interaction.user.id)
        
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
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    # ⏹️ BUTTON: Stop Autopost - DIPERBAIKI
    @discord.ui.button(label="⏹️ Stop", style=discord.ButtonStyle.danger, emoji="⏹️")
    async def stop_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Hentikan autopost"""
        if not self.has_config:
            await interaction.response.send_message("❌ Anda belum memiliki config autopost!", ephemeral=True)
            return
        
        success = await self.stop_user_autopost(interaction.user.id)
        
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
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    # 📈 BUTTON: Stats Autopost - DIPERBAIKI
    @discord.ui.button(label="📈 Stats", style=discord.ButtonStyle.blurple, emoji="📈")
    async def stats_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Tampilkan statistik autopost"""
        if not self.has_config:
            await interaction.response.send_message("❌ Anda belum memiliki config autopost!", ephemeral=True)
            return
        
        stats = await self.get_user_stats(interaction.user.id)
        
        embed = discord.Embed(
            title="📈 **STATISTIK AUTOPOST**",
            color=Config.COLORS['premium']
        )
        
        if stats:
            embed.add_field(name="📤 Total Post", value=stats.get('total_posts', 0), inline=True)
            embed.add_field(name="🟢 Success", value=stats.get('success_count', 0), inline=True)
            embed.add_field(name="🔴 Failed", value=stats.get('failed_count', 0), inline=True)
            # Hitung success rate
            total = stats.get('total_posts', 1)
            success = stats.get('success_count', 0)
            success_rate = (success / total) * 100 if total > 0 else 0
            embed.add_field(name="📊 Success Rate", value=f"{success_rate:.1f}%", inline=True)
        else:
            embed.add_field(name="ℹ️ Info", value="Tidak ada data statistik tersedia", inline=False)
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    # ✏️ BUTTON: Edit Config
    @discord.ui.button(label="✏️ Edit Config", style=discord.ButtonStyle.primary, emoji="✏️")
    async def edit_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Edit config yang sudah ada"""
        if not self.has_config:
            await interaction.response.send_message("❌ Anda belum memiliki config autopost!", ephemeral=True)
            return
        
        # Jika multiple configs, tampilkan pilihan
        if len(self.configs) > 1:
            embed = discord.Embed(
                title="📋 **PILIH CONFIG UNTUK DIEDIT**",
                description="Pilih konfigurasi yang ingin diedit:",
                color=Config.COLORS['info']
            )
            from cogs.views.config_views import ConfigSelectView
            view = ConfigSelectView(self.bot, self.configs)
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
        else:
            # Jika hanya satu, langsung edit
            modal = EditAutopostModal(self.bot, self.configs[0])
            await interaction.response.send_modal(modal)
    
    # 🗑️ BUTTON: Hapus Config
    @discord.ui.button(label="🗑️ Hapus", style=discord.ButtonStyle.danger, emoji="🗑️")
    async def delete_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Hapus config autopost"""
        if not self.has_config:
            await interaction.response.send_message("❌ Anda belum memiliki config autopost!", ephemeral=True)
            return
        
        # Jika multiple configs, tampilkan pilihan hapus
        if len(self.configs) > 1:
            embed = discord.Embed(
                title="🗑️ **PILIH CONFIG UNTUK DIHAPUS**",
                description="Pilih konfigurasi yang ingin dihapus:",
                color=Config.COLORS['error']
            )
            from cogs.views.config_views import DeleteConfigView
            view = DeleteConfigView(self.bot, self.configs)
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
        else:
            # Konfirmasi hapus untuk single config
            config = self.configs[0]
            embed = discord.Embed(
                title="🗑️ **KONFIRMASI HAPUS**",
                description=f"Apakah Anda yakin ingin menghapus config untuk channel <#{config['channel_id']}>?",
                color=Config.COLORS['warning']
            )
            from cogs.views.config_views import ConfirmDeleteView
            view = ConfirmDeleteView(self.bot, config)
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
    
    # 🔧 HELPER METHODS UNTUK BUTTON
    async def get_user_config(self, user_id):
        """Dapatkan config user"""
        try:
            conn = await self.bot.db.get_connection()
            async with conn.execute('''
                SELECT uac.*, u.discord_id 
                FROM user_autopost_config uac
                JOIN users u ON uac.user_id = u.user_id
                WHERE u.discord_id = ?
            ''', (user_id,)) as cursor:
                row = await cursor.fetchone()
                if row:
                    columns = [description[0] for description in cursor.description]
                    return dict(zip(columns, row))
                return None
        except Exception as e:
            print(f"❌ Error getting user config: {e}")
            return None
        
    async def show_autopost_status(self, interaction: discord.Interaction):
        """Tampilkan status autopost dengan info slowmode - DIPERBAIKI"""
        try:
            config = await self.get_user_config(interaction.user.id)
            
            if not config:
                embed = discord.Embed(
                    title="❌ **TIDAK ADA KONFIGURASI**",
                    description="Anda belum setup autopost! Gunakan tombol Setup Baru",
                    color=Config.COLORS['error']
                )
                await interaction.followup.send(embed=embed)
                return
            
            # Deteksi slowmode channel
            slowmode_info = await self.get_channel_slowmode_info(
                config['user_token'], 
                config['channel_id']
            )
            
            manager = self.bot.get_cog('AutopostManager')
            is_running = False
            
            # ✅ PERBAIKAN: Cara yang benar untuk cek apakah config sedang berjalan
            if manager and config['config_id'] in manager.active_posts:
                thread, stop_event = manager.active_posts[config['config_id']]
                is_running = thread.is_alive() if thread else False
            
            embed = discord.Embed(
                title="📊 **STATUS AUTOPOST**",
                color=Config.COLORS['info']
            )
            
            # Info dasar
            embed.add_field(name="🔧 Status", value="🟢 Berjalan" if is_running else "🔴 Berhenti", inline=True)
            embed.add_field(name="📺 Channel", value=f"<#{config['channel_id']}>", inline=True)
            embed.add_field(name="⏰ Interval", value=f"{config['interval']}±{config['variance']}m", inline=True)
            
            # Info slowmode
            if slowmode_info['has_slowmode']:
                slowmode_value = f"✅ **{slowmode_info['slowmode_minutes']:.1f} menit**"
                if slowmode_info['needs_adjustment']:
                    slowmode_value += f"\n⚠️ Interval disesuaikan: **{slowmode_info['safe_interval']:.1f}m**"
            else:
                slowmode_value = "❌ Tidak ada"
            
            embed.add_field(name="🐌 Slowmode Channel", value=slowmode_value, inline=True)
            
            # ✅ PERBAIKAN: Handle pesan dengan aman
            message = config.get('message', 'Tidak ada pesan')
            if message is None:
                message = 'Tidak ada pesan'
            message_preview = message[:100] + "..." if len(message) > 100 else message
            embed.add_field(name="💬 Pesan", value=f"```{message_preview}```", inline=False)
            
            embed.add_field(name="🔐 Token Status", value="✅ Valid" if config.get('user_token') else "❌ Invalid", inline=True)
            
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            error_embed = discord.Embed(
                title="❌ **ERROR**",
                description=f"Terjadi error: {str(e)}",
                color=Config.COLORS['error']
            )
            await interaction.followup.send(embed=error_embed)

    async def get_channel_slowmode_info(self, user_token, channel_id):
        """Dapatkan info slowmode channel - DIPERBAIKI"""
        try:
            manager = self.bot.get_cog('AutopostManager')
            if manager:
                slowmode_seconds = await manager.detect_channel_slowmode(user_token, channel_id)
                slowmode_minutes = slowmode_seconds / 60
                
                # Cek apakah perlu penyesuaian
                needs_adjustment = slowmode_seconds > 0
                safe_interval = max(1, slowmode_minutes + 0.5) if needs_adjustment else 0  # +30 detik buffer
                
                return {
                    'has_slowmode': slowmode_seconds > 0,
                    'slowmode_seconds': slowmode_seconds,
                    'slowmode_minutes': slowmode_minutes,
                    'needs_adjustment': needs_adjustment,
                    'safe_interval': safe_interval
                }
        except Exception as e:
            print(f"❌ Error getting slowmode info: {e}")
        
        return {
            'has_slowmode': False,
            'slowmode_seconds': 0,
            'slowmode_minutes': 0,
            'needs_adjustment': False,
            'safe_interval': 0
        }
    
    async def start_user_autopost(self, user_id):
        """Mulai autopost untuk user"""
        try:
            manager = self.bot.get_cog('AutopostManager')
            if manager:
                return await manager.start_user_autopost(user_id)
            return False
        except Exception as e:
            print(f"❌ Error starting autopost: {e}")
            return False
    
    async def stop_user_autopost(self, user_id):
        """Hentikan autopost untuk user"""
        try:
            manager = self.bot.get_cog('AutopostManager')
            if manager:
                return await manager.stop_user_autopost(user_id)
            return False
        except Exception as e:
            print(f"❌ Error stopping autopost: {e}")
            return False
    
    async def get_user_stats(self, user_id):
        """Dapatkan statistik user"""
        try:
            manager = self.bot.get_cog('AutopostManager')
            if manager:
                return await manager.get_user_stats(user_id)
            return {}
        except Exception as e:
            print(f"❌ Error getting stats: {e}")
            return {}