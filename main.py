import disnake
from disnake.ext import commands
import random
import asyncio
import os

# --- НАСТРОЙКИ ---
# Чтобы бот работал локально, замени os.getenv на свой НОВЫЙ токен в кавычках
# Но при заливке на хостинг лучше оставить как есть:
TOKEN = "MTQ4NzE0NTg1MzA4ODE3MDEwNQ.G-meu9.CzJ8PbiyiuhDdyA-p6SPjXzPIqeBJxWPDFY9SY"

DATA = {
    "catastrophes": [
        "Ядерная зима: Температура -50°C. Бункер на 50 лет, еды мало.",
        "Зомби-апокалипсис: Вирус в слюне. Бункер на 10 лет, есть оружие.",
        "Грибковая пандемия: Споры в воздухе. Бункер на 20 лет, герметичен."
    ],
    "professions": ["Хирург", "Инженер", "Агроном", "Программист", "Повар", "Спецназовец", "Учитель"],
    "health": ["Идеальное", "Астма", "Диабет", "Бесплодие", "Слабое зрение", "Аллергия на всё"],
    "hobbies": ["Стрельба", "Кулинария", "Гитара", "Паркур", "Бокс", "Шахматы"],
    "luggage": ["Набор семян", "Пистолет", "Аптечка", "Топор", "Фонарик", "Рация"]
}

bot = commands.Bot(command_prefix="!", intents=disnake.Intents.all())


class GameState:
    def __init__(self):
        self.players = {}
        self.is_started = False
        self.votes = {}


game = GameState()


# --- ЛОББИ ---
class LobbyView(disnake.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @disnake.ui.button(label="Вступить в игру", style=disnake.ButtonStyle.green)
    async def join(self, button: disnake.ui.Button, inter: disnake.MessageInteraction):
        if inter.author.id not in game.players:
            game.players[inter.author.id] = {
                "member": inter.author,
                "prof": random.choice(DATA["professions"]),
                "health": random.choice(DATA["health"]),
                "hobby": random.choice(DATA["hobbies"]),
                "item": random.choice(DATA["luggage"]),
                "alive": True
            }
            await inter.response.send_message(f"✅ {inter.author.display_name} готов!", ephemeral=True)
        else:
            await inter.response.send_message("Ты уже в игре!", ephemeral=True)


# --- ГОЛОСОВАНИЕ ---
class VoteSelect(disnake.ui.Select):
    def __init__(self, options):
        super().__init__(placeholder="Кого выгоняем?", options=options)

    async def callback(self, inter: disnake.MessageInteraction):
        victim_id = int(self.values[0])
        game.votes[victim_id] = game.votes.get(victim_id, 0) + 1
        await inter.response.send_message("Голос учтен!", ephemeral=True)


@bot.event
async def on_ready():
    print(f"✅ Бот {bot.user} запущен!")


@bot.command()
async def lobby(ctx):
    game.players = {}
    game.is_started = False
    embed = disnake.Embed(title="☢️ БУНКЕР: РЕГИСТРАЦИЯ", description="Нажми кнопку ниже!", color=0x2b2d31)
    await ctx.send(embed=embed, view=LobbyView())


@bot.command()
async def start(ctx):
    if len(game.players) < 2:
        return await ctx.send("Нужно минимум 2 человека!")

    game.is_started = True
    cat = random.choice(DATA["catastrophes"])
    await ctx.send(embed=disnake.Embed(title="🚨 КАТАСТРОФА", description=cat, color=disnake.Color.red()))

    for p_id, p in game.players.items():
        card = disnake.Embed(title="📝 ТВОЯ КАРТОЧКА", color=disnake.Color.blue())
        card.add_field(name="🏢 Профессия", value=p["prof"])
        card.add_field(name="❤️ Здоровье", value=p["health"])
        card.add_field(name="🎒 Предмет", value=p["item"])
        try:
            await p["member"].send(embed=card)
        except:
            await ctx.send(f"❌ Не смог отправить карту {p['member'].mention}")

    await ctx.send("📢 Карты в ЛС! Обсуждаем 3 минуты, затем голосование `!vote`.")


@bot.command()
async def vote(ctx):
    if not game.is_started: return
    game.votes = {}
    opts = [disnake.SelectOption(label=p["member"].display_name, value=str(id))
            for id, p in game.players.items() if p["alive"]]

    view = disnake.ui.View();
    view.add_item(VoteSelect(opts))
    await ctx.send("🗳 **ГОЛОСОВАНИЕ!** У вас 30 секунд.", view=view)
    await asyncio.sleep(30)

    if game.votes:
        ex_id = max(game.votes, key=game.votes.get)
        game.players[ex_id]["alive"] = False
        await ctx.send(f"🚪 Из бункера выгнан: **{game.players[ex_id]['member'].display_name}**")
    else:
        await ctx.send("Никто не проголосовал.")


# Запуск (замени TOKEN на свой новый токен для теста на ПК)
bot.run(TOKEN)