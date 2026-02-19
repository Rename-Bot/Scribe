import discord
from discord.ext import commands
from discord import app_commands
from flask import Flask
from threading import Thread
import os
import json

# --- 1. WEB SERVER FOR RENDER ---
app = Flask('')
@app.route('/')
def home(): return "Scribe is online!"

def run(): app.run(host='0.0.0.0', port=8080)
def keep_alive(): Thread(target=run).start()

# --- 2. DATABASE LOGIC ---
DATA_FILE = "scribe_config.json"

def load_config():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f: return json.load(f)
    return {}

def save_config(config):
    with open(DATA_FILE, "w") as f: json.dump(config, f, indent=4)

# --- 3. FONT DICTIONARY ---
FONTS = {
    "script": lambda t: t.translate(str.maketrans(
        "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz",
        "𝓐𝓑𝓒𝓓𝓔𝓕𝓖𝓗𝓘𝓙𝓚𝓛𝓜𝓝𝓞𝓟𝓠𝓡𝓢𝓣𝓤𝓥𝓦𝓧𝓨𝓩𝓪𝓫𝓬𝓭𝓮𝓯𝓰𝓱𝓲𝓳𝓴𝓵𝓶𝓷𝓸𝓹𝓺𝓻𝓼𝓽𝓾𝓿𝔀𝔁𝔂𝔃")),
    "medieval": lambda t: t.translate(str.maketrans(
        "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz",
        "𝕬𝕭𝕮𝕯𝕰𝕱𝕲𝕳𝕴𝕵𝕶𝕷𝕸𝕹𝕺𝕻𝕼𝕽𝕾𝕿𝖀𝖁𝖂𝖃𝖄𝖅𝖆𝖇𝖈𝖉𝖊𝖋𝖌𝖍𝖎𝖏𝖐𝖑𝖒𝖓𝖔𝖕𝖖𝖗𝖘𝖙𝖚𝖛𝖜𝖝𝖞𝖟")),
    "asian": lambda t: t.translate(str.maketrans(
        "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz",
        "卂乃匚ᗪ乇千Ꮆ卄丨ﾌҜㄥ爪几ㄖ卩Ɋ尺丂ㄒㄩᐯ山乂ㄚ乙卂乃匚ᗪ乇千Ꮆ卄丨ﾌҜㄥ爪几ㄖ卩Ɋ尺丂ㄒㄩᐯ山乂ㄚ乙")),
    "monospace": lambda t: t.translate(str.maketrans(
        "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz",
        "𝙰𝙱𝙲𝙳𝙴𝙵𝙶𝙷𝙸𝙹𝙺𝙻𝙼𝙽𝙾𝙿𝚀𝚁𝚂𝚃𝚄𝚅𝚆𝚇𝚈𝚉𝚊𝚋𝚌𝚍𝚎𝚏𝚐𝚑𝚒𝚓𝚔𝚕𝚖𝚗𝚘𝚙𝚚𝚛𝚜𝚝𝚞𝚟𝚠𝚡𝚢𝚣")),
    "circled": lambda t: t.translate(str.maketrans(
        "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz",
        "ⒶⒷⒸⒹⒺⒻⒼⒽⒾⒿⓀⓁⓂⓃⓄⓅⓆⓇⓈⓉⓊⓋⓌⓍⓎⓏⓐⓑⓒⓓⓔⓕⓖⓗⓘⓙⓚⓛⓜⓝⓞⓟⓠⓡⓢⓣⓤⓥⓦⓧⓨⓩ"))
}

# --- 4. BOT CLASS ---
class Scribe(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        # This makes slash commands appear in Discord
        await self.tree.sync()

bot = Scribe()

# --- 5. LOGIC ENGINE ---
async def apply_scribe_style(member):
    config = load_config()
    guild_id = str(member.guild.id)
    if guild_id not in config: return

    # Sort roles to find the highest configured one
    for role in reversed(member.roles):
        role_id = str(role.id)
        if role_id in config[guild_id]:
            data = config[guild_id][role_id]
            base_name = member.global_name or member.name
            
            font_func = FONTS.get(data['font'])
            new_name = font_func(base_name) if font_func else base_name
            final_nick = f"{data['prefix']}{new_name}"[:32]

            if member.nick != final_nick:
                try: await member.edit(nick=final_nick)
                except discord.Forbidden: pass
            return

# --- 6. SLASH COMMANDS ---
@bot.tree.command(name="setrole", description="Assign a font and prefix to a role")
@app_commands.describe(role="The role to target", font="Font style (script, medieval, asian, etc)", prefix="Emoji or text")
async def setrole(interaction: discord.Interaction, role: discord.Role, font: str, prefix: str = ""):
    if not interaction.user.guild_permissions.administrator:
        return await interaction.response.send_message("❌ Admin only!", ephemeral=True)

    if font.lower() not in FONTS:
        return await interaction.response.send_message(f"❌ Invalid font. Use `/listfonts`.", ephemeral=True)

    config = load_config()
    gid = str(interaction.guild.id)
    if gid not in config: config[gid] = {}
    
    config[gid][str(role.id)] = {"font": font.lower(), "prefix": prefix}
    save_config(config)
    await interaction.response.send_message(f"✅ Role **{role.name}** updated!")

@bot.tree.command(name="listfonts", description="Show all available fonts")
async def listfonts(interaction: discord.Interaction):
    sample = "Scribe"
    text = "\n".join([f"**{name}**: {func(sample)}" for name, func in FONTS.items()])
    await interaction.response.send_message(f"📜 **Available Fonts:**\n{text}")

# --- 7. AUTOMATION ---
@bot.event
async def on_member_update(before, after):
    if before.roles != after.roles: await apply_scribe_style(after)

@bot.event
async def on_user_update(before, after):
    for guild in bot.guilds:
        member = guild.get_member(after.id)
        if member: await apply_scribe_style(member)

if __name__ == "__main__":
    keep_alive()
    bot.run(os.environ.get('DISCORD_TOKEN'))
