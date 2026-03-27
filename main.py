import disnake
from disnake.ext import commands
import random
import asyncio

# --- НАСТРОЙКИ ИГРЫ ---
TOKEN = "MTQ4NzE0NTg1MzA4ODE3MDEwNQ.G-meu9.CzJ8PbiyiuhDdyA-p6SPjXzPIqeBJxWPDFY9SY"

DATA = {
    "catastrophes": [
        "Ядерная зима: Температура -50°C. Бункер рассчитан на 50 лет, еды впритык.",
        "Зомби-апокалипсис: Вирус передается через укус. Бункер на 10 лет, есть оружие.",
        "Пандемия грибка: Споры в воздухе. Бункер на 20 лет, отличная фильтрация воздуха."
    ],
    "professions": ["Хирург", "Инженер", "Агроном", "Программист", "Повар", "Ученый"],
    "health": ["Идеальное", "Астма", "Диабет", "Бесплодие", "Слепота на один глаз"],
    "hobbies": ["Стрельба", "Кулинария", "Гитара", "Паркур", "Бокс"],
    "luggage": ["Набор семян", "Пистолет", "Аптечка", "Топор", "Фонарик"]
}

bot = commands.Bot(command_prefix="!", intents=disnake.Intents.all())


class Game:
    def __init__(self):
        self.players = {}  # ID : {data}
        self.is_started = False
        self.votes = {}  # ID_кого_голосуют : кол-во голосов


game = Game()


# --- КНОПКА РЕГИСТРАЦИИ ---
class LobbyView(disnake.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @disnake.ui.button(label="Вступить в игру", style=disnake.ButtonStyle.green, custom_id="join_btn")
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
            await inter.response.send_message(f"✅ {inter.author.display_name} в лобби!", ephemeral=True)
        else:
            await inter.response.send_message("Вы уже в игре!", ephemeral=True)


# --- МЕНЮ ГОЛОСОВАНИЯ ---
class VoteView(disnake.ui.View):
    def __init__(self, options):
        super().__init__(timeout=30)
        self.add_item(VoteSelect(options))


class VoteSelect(disnake.ui.Select):
    def __init__(self, options):
        super().__init__(placeholder="Выберите, кого изгнать...", options=options)

    async def callback(self, inter: disnake.MessageInteraction):
        victim_id = int(self.values[0])
        game.votes[victim_id] = game.votes.get(victim_id, 0) + 1
        await inter.response.send_message(f"Ваш голос принят!", ephemeral=True)


# --- КОМАНДЫ ---

@bot.command()
async def lobby(ctx):
    """Создает лобби для сбора игроков"""
    game.players = {}
    game.is_started = False
    embed = disnake.Embed(
        title="☢️ БУНКЕР: РЕГИСТРАЦИЯ",
        description="Нажмите кнопку, чтобы получить шанс на спасение!",
        color=0x2f3136
    )
    await ctx.send(embed=embed, view=LobbyView())


@bot.command()
async def start(ctx):
    """Раздает карты и запускает игру"""
    if len(game.players) < 2:
        return await ctx.send("Нужно минимум 2 игрока!")

    game.is_started = True
    catastrophe = random.choice(DATA["catastrophes"])

    # Объявляем катастрофу
    embed = disnake.Embed(title="🚨 ВНИМАНИЕ: КАТАСТРОФА", description=catastrophe, color=disnake.Color.red())
    await ctx.send(embed=embed)

    # Рассылаем карты в ЛС
    for p_id, p_data in game.players.items():
        card = disnake.Embed(title="📝 Твои данные выжившего", color=0x3498db)
        card.add_field(name="🏢 Профессия", value=p_data["prof"])
        card.add_field(name="❤️ Здоровье", value=p_data["health"])
        card.add_field(name="🎒 Багаж", value=p_data["item"])
        try:
            await p_data["member"].send(embed=card)
        except:
            await ctx.send(f"⚠️ Не смог отправить карту {p_data['member'].mention} (закрой ЛС)")

    await ctx.send("🗂 Карты разосланы в ЛС! Начинайте обсуждение (3 минуты).")
    await asyncio.sleep(180)  # Ждем 3 минуты
    await ctx.send("⌛ Время обсуждения вышло! Пора голосовать: `!vote_kick`")


@bot.command()
async def vote_kick(ctx):
    """Запускает процесс голосования"""
    if not game.is_started: return
    game.votes = {}

    options = []
    for p_id, p_data in game.players.items():
        if p_data["alive"]:
            options.append(disnake.SelectOption(label=p_data["member"].display_name, value=str(p_id)))

    await ctx.send("🗳 **ГОЛОСОВАНИЕ!** У вас 30 секунд, чтобы выбрать лишнего.", view=VoteView(options))
    await asyncio.sleep(30)

    if not game.votes:
        return await ctx.send("Никто не проголосовал. Все остаются!")

    # Ищем того, у кого больше всех голосов
    expelled_id = max(game.votes, key=game.votes.get)
    game.players[expelled_id]["alive"] = False

    await ctx.send(
        f"🚪 По результатам голосования бункер покидает: **{game.players[expelled_id]['member'].display_name}**")


bot.run(TOKEN)
