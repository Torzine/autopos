import discord
from discord.ext import commands
from discord import app_commands
from config import Config
import aiosqlite

class Economy(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.pending_tickets = {}
        self.waiting_proof = set()
        
    @app_commands.command(name="beli", description="Beli paket subscription autopost")
    @app_commands.describe(paket="Pilih paket yang diinginkan")
    @app_commands.choices(paket=[
        app_commands.Choice(name="1 Bulan - Rp 10.000", value="1 bulan"),
        app_commands.Choice(name="3 Bulan - Rp 25.000", value="3 bulan"),
        app_commands.Choice(name="5 Bulan - Rp 45.000", value="5 bulan")
    ])
    @app_commands.allowed_contexts(guilds=True, dms=True)
    async def beli_slash(self, interaction: discord.Interaction, paket: app_commands.Choice[str]):
        """Slash command untuk pembelian - DIPERBAIKI"""
        
        # Validasi paket
        if paket.value not in Config.PLANS:
            error_embed = discord.Embed(
                title="❌ **PAKET TIDAK VALID**",
                description=f"Paket `{paket.value}` tidak ditemukan dalam sistem.",
                color=Config.COLORS['error']
            )
            await interaction.response.send_message(embed=error_embed, ephemeral=True)
            return
        
        plan_name = paket.value
        plan_data = Config.PLANS[plan_name]
        
        discord_id = interaction.user.id
        username = str(interaction.user)
        
        # Validasi: user tidak sedang menunggu bukti
        if discord_id in self.waiting_proof:
            warning_embed = discord.Embed(
                title="⏳ **TIKET MASIH BERJALAN**",
                description="Anda masih memiliki tiket yang menunggu bukti transfer!",
                color=Config.COLORS['warning']
            )
            await interaction.response.send_message(embed=warning_embed, ephemeral=True)
            return
        
        # Buat tiket di database
        ticket_id = await self.bot.db.create_ticket(discord_id, username, plan_name)
        
        if not ticket_id:
            error_embed = discord.Embed(
                title="❌ **GAGAL MEMBUAT TIKET**",
                description="Terjadi error saat membuat tiket. Silakan coba lagi.",
                color=Config.COLORS['error']
            )
            await interaction.response.send_message(embed=error_embed, ephemeral=True)
            return
        
        self.pending_tickets[discord_id] = ticket_id
        self.waiting_proof.add(discord_id)
        
        # Kirim instruksi
        instructions_embed = discord.Embed(
            title="💡 **INSTRUKSI UPLOAD BUKTI TRANSFER**",
            color=0x3498db
        )
        instructions_embed.add_field(
            name="📱 Cara dari HP:",
            value="1. Screenshot bukti transfer\n2. Tap icon '+' di input chat\n3. Pilih file screenshot\n4. Kirim",
            inline=True
        )
        instructions_embed.add_field(
            name="💻 Cara dari PC:",
            value="1. Screenshot bukti transfer\n2. Drag & drop file ke chat\n3. Atau klik 'Upload File'\n4. Kirim",
            inline=True
        )
        
        await interaction.response.send_message(embed=instructions_embed, ephemeral=True)

    # ✅ PERBAIKI: Event listener dengan indentasi yang benar
    @commands.Cog.listener()
    async def on_message(self, message):
        """Handle bukti transfer dari user - DIPERBAIKI"""
        
        if message.author.bot:
            return
        
        discord_id = message.author.id
        
        # Cek jika user sedang menunggu untuk mengirim bukti
        if discord_id in self.waiting_proof and discord_id in self.pending_tickets:
            if message.attachments:
                ticket_id = self.pending_tickets[discord_id]
                proof_url = message.attachments[0].url
                
                if ticket_id:
                    await self.bot.db.update_ticket_proof(ticket_id, proof_url)
                    
                    # Konfirmasi ke user
                    confirm_embed = discord.Embed(
                        title="✅ **BUKTI TRANSFER DITERIMA**",
                        description=f"Bukti transfer untuk tiket **#{ticket_id}** telah diterima!",
                        color=Config.COLORS['success']
                    )
                    await message.channel.send(embed=confirm_embed)
                    
                    # Notify admin
                    await self.notify_admin(ticket_id, message.author, proof_url)
                    
                    # Hapus dari waiting list
                    self.waiting_proof.discard(discord_id)
                else:
                    await message.channel.send("❌ Error: Ticket ID tidak valid.")
            else:
                # Remind user untuk kirim gambar
                reminder_embed = discord.Embed(
                    title="❌ **BUKTI TRANSFER DIBUTUHKAN**",
                    description="Harap kirim bukti transfer sebagai **file gambar**!",
                    color=Config.COLORS['error']
                )
                await message.channel.send(embed=reminder_embed)
    
    async def notify_admin(self, ticket_id: int, user, proof_url: str):
        """Kirim notifikasi ke admin channel"""
        try:
            admin_channel = self.bot.get_channel(Config.ADMIN_CHANNEL)
            if admin_channel:
                embed = discord.Embed(
                    title="🎫 **BUKTI TRANSFER DITERIMA**",
                    description=f"Tiket **#{ticket_id}** menunggu approval",
                    color=Config.COLORS['warning']
                )
                embed.add_field(name="👤 User", value=f"{user} (`{user.id}`)", inline=True)
                embed.add_field(name="📸 Bukti Transfer", value=f"[Lihat Gambar]({proof_url})", inline=True)
                embed.set_image(url=proof_url)
                embed.add_field(
                    name="⚡ Actions", 
                    value=f"`!approve {ticket_id}` - Approve pembayaran\n`!reject {ticket_id}` - Tolak pembayaran",
                    inline=False
                )
                    
                await admin_channel.send(embed=embed)
        except Exception as e:
            print(f"Error notifying admin: {e}")

async def setup(bot):
    await bot.add_cog(Economy(bot))