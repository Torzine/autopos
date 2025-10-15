# cogs/admin.py

import discord
from discord.ext import commands
from config import Config
import datetime

def is_admin_or_owner():
    async def predicate(ctx):
        if await ctx.bot.is_owner(ctx.author):
            return True
        return await ctx.bot.db.is_admin(ctx.author.id)
    return commands.check(predicate)

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command()
    @commands.is_owner()
    async def addadmin(self, ctx, member: discord.Member):
        conn = await self.bot.db.get_connection()
        await conn.execute('INSERT OR IGNORE INTO admins (discord_id, username) VALUES (?, ?)', (member.id, str(member)))
        await conn.commit()
        await ctx.send(f"✅ {member.mention} ditambahkan sebagai admin!")

    @commands.command()
    @commands.is_owner()
    async def removeadmin(self, ctx, member: discord.Member):
        conn = await self.bot.db.get_connection()
        await conn.execute("DELETE FROM admins WHERE discord_id = ?", (member.id,))
        await conn.commit()
        await ctx.send(f"🗑️ {member.mention} dihapus dari admin.")

    @commands.command()
    @is_admin_or_owner()
    async def listadmins(self, ctx):
        conn = await self.bot.db.get_connection()
        async with conn.execute("SELECT discord_id, username FROM admins") as cursor:
            rows = await cursor.fetchall()
        if not rows:
            return await ctx.send("❌ Belum ada admin terdaftar.")
        
        desc = "\n".join([f"<@{row[0]}> ({row[1]})" for row in rows])
        embed = discord.Embed(title="👑 Daftar Admin", description=desc, color=Config.COLORS['info'])
        await ctx.send(embed=embed)

    @commands.command()
    @is_admin_or_owner()
    async def approve(self, ctx, ticket_id: int = None):
        if ticket_id is None:
            pending_tickets = await self.bot.db.get_pending_tickets()
            if not pending_tickets:
                return await ctx.send("📭 Tidak ada tiket pending.")
            
            embed = discord.Embed(title="📋 Tiket Pending", color=Config.COLORS['warning'])
            for t in pending_tickets[:10]:
                embed.add_field(name=f"🎫 Tiket #{t['ticket_id']}", value=f"👤 {t['username']} (<@{t['discord_id']}>)\n💳 {t['plan_type']}", inline=False)
            return await ctx.send(embed=embed)

        ticket_info = await self.bot.db.get_ticket_info(ticket_id)
        if not ticket_info:
            return await ctx.send(f"❌ Tiket #{ticket_id} tidak ditemukan.")

        discord_id = ticket_info['discord_id']
        plan_type = ticket_info['plan_type']
        if plan_type not in Config.PLANS:
            return await ctx.send(f"❌ Plan `{plan_type}` tidak valid.")

        plan_data = Config.PLANS[plan_type]
        result = await self.bot.db.renew_subscription(discord_id, plan_type, plan_data['price'], plan_data['days'])

        if result['success']:
            await self.bot.db.update_ticket_status(ticket_id, 'approved', ctx.author.id, "Payment approved")
            user = self.bot.get_user(discord_id)
            if user:
                try:
                    # --- PERUBAHAN DI SINI: Field "Paket" dihapus ---
                    user_embed = discord.Embed(
                        title="🎉 Langganan Disetujui",
                        description="Pembayaran Anda telah diverifikasi!",
                        color=Config.COLORS['success']
                    )
                    user_embed.add_field(name="⏰ Masa Aktif", value=f"{plan_data['days']} hari", inline=False)
                    user_embed.add_field(name="📅 Berlaku Hingga", value=result['new_end_date'].strftime("%d/%m/%Y"))
                    await user.send(embed=user_embed)
                except discord.Forbidden:
                    await ctx.send(f"⚠️ Tidak bisa DM user <@{discord_id}>.")
            await ctx.send(f"✅ Tiket #{ticket_id} disetujui.")
        else:
            await ctx.send(f"❌ Gagal approve tiket: {result['error']}")

    @commands.command()
    @is_admin_or_owner()
    async def reject(self, ctx, ticket_id: int, *, alasan: str = "Tidak disebutkan"):
        ticket_info = await self.bot.db.get_ticket_info(ticket_id)
        if not ticket_info:
            return await ctx.send(f"❌ Tiket #{ticket_id} tidak ditemukan.")

        await self.bot.db.update_ticket_status(ticket_id, 'rejected', ctx.author.id, alasan)
        discord_id = ticket_info['discord_id']
        user = self.bot.get_user(discord_id)
        if user:
            try:
                embed = discord.Embed(title="❌ Tiket Ditolak", description=f"Tiket **#{ticket_id}** ditolak.", color=Config.COLORS['error'])
                embed.add_field(name="Alasan", value=alasan, inline=False)
                await user.send(embed=embed)
            except discord.Forbidden:
                pass
        await ctx.send(f"❌ Tiket #{ticket_id} ditolak.")

    @commands.command()
    @is_admin_or_owner()
    async def debug_ticket(self, ctx, ticket_id: int):
        ticket_info = await self.bot.db.get_ticket_info(ticket_id)
        if not ticket_info:
            return await ctx.send(f"❌ Tiket #{ticket_id} tidak ditemukan.")
        
        embed = discord.Embed(title=f"🔧 Debug Tiket #{ticket_id}", color=Config.COLORS['info'])
        for k, v in ticket_info.items():
            embed.add_field(name=k, value=f"`{v}`", inline=False)
        await ctx.send(embed=embed)

    @commands.command()
    @is_admin_or_owner()
    async def expire(self, ctx, discord_id: int):
        conn = await self.bot.db.get_connection()
        await conn.execute("UPDATE subscriptions SET status='expired' WHERE user_id=(SELECT user_id FROM users WHERE discord_id=?) AND status='active'", (discord_id,))
        await conn.commit()
        await ctx.send(f"⏳ Langganan user <@{discord_id}> dipaksa expired.")

    @commands.command()
    @is_admin_or_owner()
    async def delete_ticket(self, ctx, ticket_id: int):
        conn = await self.bot.db.get_connection()
        await conn.execute("DELETE FROM tickets WHERE ticket_id = ?", (ticket_id,))
        await conn.commit()
        await ctx.send(f"🗑️ Tiket #{ticket_id} dihapus.")

    @commands.command()
    @is_admin_or_owner()
    async def stats(self, ctx):
        conn = await self.bot.db.get_connection()
        async with conn.execute("SELECT COUNT(*) FROM users") as c:
            users = (await c.fetchone())[0]
        async with conn.execute("SELECT COUNT(*) FROM subscriptions WHERE status='active'") as c:
            active = (await c.fetchone())[0]
        embed = discord.Embed(title="📊 Statistik", color=Config.COLORS['info'])
        embed.add_field(name="👥 Total Users", value=users)
        embed.add_field(name="✅ Active Subscriptions", value=active)
        await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Admin(bot))