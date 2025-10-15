# cogs/purger.py

import discord
from discord.ext import commands
from discord import app_commands
import datetime

@app_commands.context_menu(name="Hapus 5 Pesan Terakhir Saya")
async def purge_self_context_menu(interaction: discord.Interaction, message: discord.Message):
    """Perintah konteks (klik kanan) untuk menghapus 5 pesan terakhir dari pengguna."""
    await interaction.response.defer(ephemeral=True, thinking=True)
    
    deleted_count = 0
    try:
        async for msg in interaction.channel.history(limit=50):
            if msg.author == interaction.user:
                await msg.delete()
                deleted_count += 1
                if deleted_count >= 5:
                    break
        
        embed = discord.Embed(
            title="✅ Pesan Dihapus",
            description=f"Berhasil menghapus **{deleted_count}** pesan terakhir Anda di channel ini.",
            color=0x00ff00
        )
        await interaction.followup.send(embed=embed)

    except discord.Forbidden:
        await interaction.followup.send("❌ Bot tidak memiliki izin untuk menghapus pesan di channel ini.")
    except Exception as e:
        await interaction.followup.send(f"❌ Terjadi error: {e}")

class Purger(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def cog_load(self) -> None:
        self.bot.tree.add_command(purge_self_context_menu)

    def cog_unload(self):
        self.bot.tree.remove_command(purge_self_context_menu.name, type=purge_self_context_menu.type)

    @app_commands.command(name="purge", description="Hapus pesan yang Anda kirim di channel ini.")
    @app_commands.describe(
        jumlah="Jumlah pesan Anda yang ingin dihapus (maksimal 100).",
        teks="Hapus hanya pesan Anda yang mengandung teks ini."
    )
    async def purge(self, interaction: discord.Interaction, jumlah: app_commands.Range[int, 1, 100], teks: str = None):
        await interaction.response.defer(ephemeral=True, thinking=True)

        try:
            deleted_messages_count = 0
            channel = interaction.channel

            if isinstance(channel, discord.DMChannel):
                def check_dm_message(message):
                    if message.author != interaction.user: return False
                    if teks and teks.lower() not in message.content.lower(): return False
                    return True
                
                async for message in channel.history(limit=jumlah * 5):
                    if deleted_messages_count >= jumlah:
                        break
                    if check_dm_message(message):
                        await message.delete()
                        deleted_messages_count += 1
            else:
                def check_server_message(message):
                    if message.author != interaction.user: return False
                    if teks and teks.lower() not in message.content.lower(): return False
                    return True
                
                deleted_messages = await channel.purge(limit=jumlah, check=check_server_message)
                deleted_messages_count = len(deleted_messages)

            embed = discord.Embed(
                title="✅ Pesan Anda Dihapus",
                description=f"Berhasil menghapus **{deleted_messages_count}** pesan Anda di channel ini.",
                color=0x00ff00
            )
            await interaction.followup.send(embed=embed)
        except Exception as e:
            print(f"Error pada /purge (self): {e}")
            await interaction.followup.send(f"❌ Terjadi error: {e}", ephemeral=True)

    # --- PERUBAHAN UTAMA DI SINI ---
    @app_commands.command(name="cleandm", description="Hapus pesan yang dikirim oleh bot di chat pribadi ini.")
    async def cleandm(self, interaction: discord.Interaction, jumlah: app_commands.Range[int, 1, 100]):
        if interaction.guild:
            await interaction.response.send_message("❌ Perintah ini hanya bisa digunakan di Direct Message (DM).", ephemeral=True)
            return

        await interaction.response.defer(ephemeral=True, thinking=True)
        
        counter = 0
        # Ambil lebih banyak pesan untuk memastikan kita menemukan jumlah yang diminta
        async for message in interaction.channel.history(limit=jumlah * 5):
            if counter >= jumlah:
                break
            
            # Hanya hapus pesan dari bot itu sendiri
            if message.author == self.bot.user:
                try:
                    await message.delete()
                    counter += 1
                except discord.HTTPException as e:
                    print(f"Gagal menghapus pesan: {e}")
        
        embed = discord.Embed(
            title="✅ Pesan Bot Dibersihkan",
            description=f"Berhasil menghapus **{counter}** pesan dari bot di percakapan ini.",
            color=0x00ff00
        )
        await interaction.followup.send(embed=embed)
    # --- AKHIR PERUBAHAN ---

async def setup(bot):
    await bot.add_cog(Purger(bot))