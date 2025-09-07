import discord
from discord.ext import tasks, commands
from discord import app_commands
from datetime import datetime, timedelta

# -------------------------
# CONFIG (edit these!)
# -------------------------
TOKEN = "MTQxMzU0NjY2Mzc0OTg4MTkxNg.GBdwJZ.10b1lLef3KsxlxU2JDYydz_dufDGuKDg-jx5WY"             # 👈 paste your bot token here
GUILD_ID = 1327115568926560296        # 👈 replace with your server ID
CHANNEL_ID = 1413559972025073924      # 👈 replace with your #spawn-timers channel ID
PIN_EMBED = True                     # keep a single pinned dashboard message
REFRESH_SECONDS = 10                 # refresh interval (5–15s recommended)

# -------------------------
# BOT SETUP
# -------------------------
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)
tree = bot.tree

# Store spawn timers in memory
spawns = {}
dash_msg_id = None

# -------------------------
# HELPERS
# -------------------------
def format_timedelta(td: timedelta):
    total_seconds = int(td.total_seconds())
    if total_seconds < 0:
        return "0m"
    hours, remainder = divmod(total_seconds, 3600)
    minutes, _ = divmod(remainder, 60)
    return f"{hours}h {minutes}m"

def format_dashboard():
    if not spawns:
        return "No ToDs registered yet."

    now = datetime.utcnow()
    in_window = []
    not_yet = []

    for spawn, tod in spawns.items():
        earliest = tod + timedelta(hours=60)
        latest = tod + timedelta(hours=84)

        if earliest <= now <= latest:
            remaining = format_timedelta(latest - now)
            in_window.append(f"🟢 **{spawn}** → Window closes in {remaining}")
        elif now < earliest:
            until_open = format_timedelta(earliest - now)
            not_yet.append(f"🔴 **{spawn}** → Window opens in {until_open}")
        else:
            not_yet.append(f"⚪ **{spawn}** → Missed window")

    desc = ""
    if in_window:
        desc += "\n**In Window:**\n" + "\n".join(in_window)
    if not_yet:
        desc += "\n**Not Yet:**\n" + "\n".join(not_yet)
    return desc

async def update_dashboard():
    global dash_msg_id
    channel = bot.get_channel(CHANNEL_ID)
    if not channel:
        return

    embed = discord.Embed(title="📊 Plane of Hate Spawn Timers", description=format_dashboard(), color=0x7289da)
    embed.set_footer(text=f"Last update: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC")

    try:
        if dash_msg_id:
            msg = await channel.fetch_message(dash_msg_id)
            await msg.edit(embed=embed)
        else:
            msg = await channel.send(embed=embed)
            dash_msg_id = msg.id
            if PIN_EMBED:
                await msg.pin()
    except Exception as e:
        print(f"Dashboard update error: {e}")

# -------------------------
# TASK LOOP
# -------------------------
@tasks.loop(seconds=REFRESH_SECONDS)
async def dashboard_task():
    await update_dashboard()

# -------------------------
# EVENTS
# -------------------------
@bot.event
async def on_ready():
    await tree.sync(guild=discord.Object(id=GUILD_ID))
    print(f"✅ Logged in as {bot.user} ({bot.user.id})")
    dashboard_task.start()

# -------------------------
# SLASH COMMANDS
# -------------------------
@tree.command(name="tod", description="Register Time of Death for a spawn", guild=discord.Object(id=GUILD_ID))
async def tod(interaction: discord.Interaction, spawn: str, time: str = None):
    if time:
        try:
            tod_time = datetime.strptime(time, "%Y-%m-%d %H:%M")
        except ValueError:
            await interaction.response.send_message("⚠️ Invalid time format. Use YYYY-MM-DD HH:MM (24h).", ephemeral=True)
            return
    else:
        tod_time = datetime.utcnow()

    spawns[spawn.upper()] = tod_time
    await interaction.response.send_message(f"📌 Registered ToD for **{spawn.upper()}** → {tod_time.strftime('%Y-%m-%d %H:%M')} UTC")
    await update_dashboard()

@tree.command(name="remove", description="Remove a registered ToD", guild=discord.Object(id=GUILD_ID))
async def remove_tod(interaction: discord.Interaction, spawn: str):
    spawn = spawn.upper()
    if spawn in spawns:
        del spawns[spawn]
        await interaction.response.send_message(f"🗑️ Removed ToD for **{spawn}**")
        await update_dashboard()
    else:
        await interaction.response.send_message(f"No ToD found for **{spawn}**")

@tree.command(name="clearall", description="Clear ALL registered ToDs", guild=discord.Object(id=GUILD_ID))
async def clear_all(interaction: discord.Interaction):
    spawns.clear()
    await interaction.response.send_message("⚠️ All ToDs cleared.")
    await update_dashboard()

# -------------------------
# PREFIX COMMANDS
# -------------------------
@bot.command(name="tod")
async def tod_cmd(ctx, spawn: str, *time: str):
    if time:
        try:
            tod_time = datetime.strptime(" ".join(time), "%Y-%m-%d %H:%M")
        except ValueError:
            await ctx.send("⚠️ Invalid time format. Use YYYY-MM-DD HH:MM (24h).")
            return
    else:
        tod_time = datetime.utcnow()

    spawns[spawn.upper()] = tod_time
    await ctx.send(f"📌 Registered ToD for **{spawn.upper()}** → {tod_time.strftime('%Y-%m-%d %H:%M')} UTC")
    await update_dashboard()

@bot.command(name="remove")
async def remove_cmd(ctx, spawn: str):
    spawn = spawn.upper()
    if spawn in spawns:
        del spawns[spawn]
        await ctx.send(f"🗑️ Removed ToD for **{spawn}**")
        await update_dashboard()
    else:
        await ctx.send(f"No ToD found for **{spawn}**")

@bot.command(name="clearall")
async def clearall_cmd(ctx):
    spawns.clear()
    await ctx.send("⚠️ All ToDs cleared.")
    await update_dashboard()

# -------------------------
# RUN
# -------------------------
bot.run(TOKEN)
