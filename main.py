import asyncio
import logging
import os
from dataclasses import dataclass
from typing import Optional

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.exceptions import TelegramBadRequest

logging.basicConfig(level=logging.INFO)

TOKEN = os.getenv("BOT_TOKEN")
if not TOKEN:
    raise RuntimeError("Не задан BOT_TOKEN. Добавьте токен в переменные окружения хостинга.")

QUESTION_SECONDS = int(os.getenv("QUESTION_SECONDS", "20"))

# Вопросы можно редактировать и дополнять. У каждого вопроса ровно один правильный вариант.
QUESTIONS = [
    {
        "series": "Друзья",
        "q": "Росс, кажется, опять всё испортил. Какую фразу он кричит, когда друзья пытаются затащить диван по лестнице?",
        "a": ["Pivot!", "Run!", "Could I BE more tired?", "We were on a break!"],
        "correct": 0,
        "explain": "Легендарное «Pivot!» — Росс руководит переноской дивана."
    },
    {
        "series": "Друзья",
        "q": "Что Джоуи категорически не готов делить с друзьями?",
        "a": ["Квартиру", "Еду", "Телевизор", "Кресло"],
        "correct": 1,
        "explain": "Joey doesn't share food! Еда — святое."
    },
    {
        "series": "Как я встретил вашу маму",
        "q": "Как Барни обычно появляется в компании, когда видит эффектную девушку?",
        "a": ["Леген… подожди-подожди… дарно!", "Я тут случайно", "Привет, я Тед", "А где мой зонтик?"],
        "correct": 0,
        "explain": "Legendary! Барни превращает даже обычное знакомство в шоу."
    },
    {
        "series": "Теория большого взрыва",
        "q": "Что Шелдон делает, прежде чем сесть на чужое место?",
        "a": ["Спрашивает разрешение", "Проверяет температуру", "Ничего — мест много", "Он всегда занимает одно и то же место"],
        "correct": 3,
        "explain": "У Шелдона есть своё идеальное место на диване."
    },
    {
        "series": "Теория большого взрыва",
        "q": "Как звучит знаменитый стук Шелдона в дверь?",
        "a": ["Один раз и тихо", "Три раза, называя имя", "Пять раз подряд", "Он звонит по видеосвязи"],
        "correct": 1,
        "explain": "Три стука и имя человека — фирменный ритуал Шелдона."
    },
    {
        "series": "Отчаянные домохозяйки",
        "q": "Что Бри могла бы сделать, если ужин слегка подгорел?",
        "a": ["Заказать пиццу и забыть", "Сказать, что так и задумано", "Подать его с идеальной улыбкой и отрицать проблему", "Устроить костёр во дворе"],
        "correct": 2,
        "explain": "Бри умеет сохранять безупречный вид даже в полном хаосе."
    },
    {
        "series": "Отчаянные домохозяйки",
        "q": "На какой улице живут главные героини?",
        "a": ["Уистерия-лейн", "Вязов", "Праймроуз-Хилл", "Сосновая аллея"],
        "correct": 0,
        "explain": "Wisteria Lane — улица, где за идеальными газонами скрывается всё самое интересное."
    },
    {
        "series": "Дикий ангел",
        "q": "Милагрос в начале истории — это скорее…",
        "a": ["Примерная тихоня из пансиона", "Девушка с характером, футболкой и любовью к футболу", "Строгая гувернантка", "Наследница модного дома"],
        "correct": 1,
        "explain": "Милагрос — энергичная девушка, выросшая при монастыре, обожающая футбол и не терпящая несправедливость."
    },
    {
        "series": "Дикий ангел",
        "q": "Как зовут главного героя, в которого влюбляется Милагрос?",
        "a": ["Иво", "Пабло", "Федерико", "Бернардо"],
        "correct": 0,
        "explain": "Иво Ди Карло — избалованный наследник, которому досталась очень непростая любовь."
    },
    {
        "series": "Клон",
        "q": "Как зовут главную героиню, чья история любви стала сердцем сериала?",
        "a": ["Самиру", "Жади", "Маизу", "Латифу"],
        "correct": 1,
        "explain": "Жади и Лукас — центральная любовная история «Клона»."
    },
    {
        "series": "Клон",
        "q": "Кто создал клона Лукаса?",
        "a": ["Али", "Мухаммед", "Доктор Аугусту Албиери", "Зейн"],
        "correct": 2,
        "explain": "Доктор Аугусту Албиери проводит эксперимент и создаёт Лео."
    },
    {
        "series": "Рик и Морти",
        "q": "Как Рик обычно относится к правилам и авторитетам?",
        "a": ["С большим уважением", "С осторожным интересом", "С сарказмом и презрением", "Сразу пишет заявление"],
        "correct": 2,
        "explain": "Рик — ходячее отрицание авторитетов, особенно если они мешают его планам."
    },
    {
        "series": "Рик и Морти",
        "q": "Какой напиток стал одним из самых узнаваемых мемных атрибутов Рика?",
        "a": ["Чай с мятой", "Растворимый кофе", "Пиво", "Какао с маршмеллоу"],
        "correct": 2,
        "explain": "Рик часто изображается с бутылкой пива."
    },
    {
        "series": "Зачарованные",
        "q": "Как называют трёх сестёр Холливелл?",
        "a": ["Три грации", "Сила трёх", "Три ведьмы с Уистерия-лейн", "Сестричество света"],
        "correct": 1,
        "explain": "Power of Three — сила трёх сестёр."
    },
    {
        "series": "Дневники вампира",
        "q": "Кто из братьев Сальваторе обычно делает вид, что ему всё равно, хотя это не так?",
        "a": ["Стефан", "Деймон", "Оба, но по-разному", "Их кот"],
        "correct": 1,
        "explain": "Деймон прячет чувства за сарказмом и бравадой."
    },
    {
        "series": "Беверли-Хиллз 90210",
        "q": "Что означает число 90210 в названии сериала?",
        "a": ["Номер школы", "Почтовый индекс", "Номер квартиры", "Год выпуска героев"],
        "correct": 1,
        "explain": "90210 — почтовый индекс района Беверли-Хиллз."
    },
    {
        "series": "Очень странные дела",
        "q": "Какой перекус особенно любит Одиннадцать?",
        "a": ["Вафли Eggo", "Оливки", "Сырные палочки", "Клубничный йогурт"],
        "correct": 0,
        "explain": "Вафли Eggo стали одним из символов Одиннадцать."
    },
    {
        "series": "Девочки Гилмор",
        "q": "Что Лорелай и Рори готовы пить почти в любое время суток?",
        "a": ["Кефир", "Кофе", "Томатный сок", "Матчу"],
        "correct": 1,
        "explain": "Кофе — практически отдельный персонаж сериала."
    },
    {
        "series": "Офис",
        "q": "Как Майкл Скотт чаще всего воспринимает себя?",
        "a": ["Скромным наблюдателем", "Лучшим начальником и душой компании", "Человеком-невидимкой", "Стажёром"],
        "correct": 1,
        "explain": "Майкл уверен, что он лучший босс. Коллеги иногда не разделяют эту уверенность."
    },
    {
        "series": "Клиника",
        "q": "Как зовут саркастичного доктора, который постоянно подкалывает Джей Ди?",
        "a": ["Доктор Кокс", "Доктор Хаус", "Доктор Келсо-младший", "Доктор Турк"],
        "correct": 0,
        "explain": "Перри Кокс — наставник Джей Ди с особенным стилем мотивации."
    },
    {
        "series": "Игра престолов",
        "q": "Какой девиз у дома Старков?",
        "a": ["Пламя и кровь", "Услышь мой рёв", "Зима близко", "Нам ярость"],
        "correct": 2,
        "explain": "Winter is Coming — предупреждение, которое лучше не игнорировать."
    },
    {
        "series": "Во все тяжкие",
        "q": "Кем работал Уолтер Уайт до того, как его жизнь резко изменилась?",
        "a": ["Учителем химии", "Полицейским", "Адвокатом", "Поваром"],
        "correct": 0,
        "explain": "Уолтер преподавал химию в школе."
    },
    {
        "series": "Секс в большом городе",
        "q": "Что Кэрри Брэдшоу чаще всего пишет для своей колонки?",
        "a": ["Рецепты", "Размышления об отношениях и свиданиях", "Спортивные прогнозы", "Новости технологий"],
        "correct": 1,
        "explain": "Отношения, любовь и свидания — главная тема её колонки."
    },
    {
        "series": "Смешанный раунд",
        "q": "В каком сериале герой регулярно произносит фразу «How you doin’?»",
        "a": ["Друзья", "Офис", "Клиника", "Клон"],
        "correct": 0,
        "explain": "Это фирменная фраза Джоуи Триббиани."
    },
    {
        "series": "Смешанный раунд",
        "q": "В каком сериале есть кофейня Central Perk?",
        "a": ["Девочки Гилмор", "Друзья", "Как я встретил вашу маму", "Теория большого взрыва"],
        "correct": 1,
        "explain": "Центральная кофейня компании — Central Perk."
    },
    {
        "series": "Смешанный раунд",
        "q": "Какой предмет помогает героям «Очень странных дел» общаться с Изнанкой в первом сезоне?",
        "a": ["Старая рация", "Микроволновка", "Полароид", "Пейджер"],
        "correct": 0,
        "explain": "Ребята используют рации, чтобы держать связь и искать Уилла."
    },
    {
        "series": "Смешанный раунд",
        "q": "Кто из этих героинь известна любовью к идеальному порядку и безупречной кухне?",
        "a": ["Фиби Буффе", "Бри Ван де Камп", "Рори Гилмор", "Одиннадцать"],
        "correct": 1,
        "explain": "Бри — перфекционистка, для которой сервировка почти вопрос чести."
    },
    {
        "series": "Смешанный раунд",
        "q": "В каком сериале есть вымышленная страна/городок Старс Холлоу?",
        "a": ["Клон", "Девочки Гилмор", "Дикий ангел", "Беверли-Хиллз 90210"],
        "correct": 1,
        "explain": "Stars Hollow — уютный городок из «Девочек Гилмор»."
    },
    {
        "series": "Смешанный раунд",
        "q": "Как называется бар, где часто собираются герои «Как я встретил вашу маму»?",
        "a": ["MacLaren’s Pub", "Central Perk", "The Bronze", "Cheers"],
        "correct": 0,
        "explain": "MacLaren’s Pub — привычное место встреч компании."
    },
    {
        "series": "Смешанный раунд",
        "q": "Кто из героев «Теории большого взрыва» — астрофизик?",
        "a": ["Шелдон", "Леонард", "Радж", "Говард"],
        "correct": 2,
        "explain": "Радж Кутраппали — астрофизик."
    },
]

@dataclass
class Game:
    chat_id: int
    host_id: int
    question_index: int = -1
    active: bool = False
    accepting: bool = False
    answers: dict = None
    scores: dict = None
    names: dict = None
    timer_task: Optional[asyncio.Task] = None
    question_message_id: Optional[int] = None

    def __post_init__(self):
        self.answers = {}
        self.scores = {}
        self.names = {}

games = {}

def is_group(message: Message) -> bool:
    return message.chat.type in ("group", "supergroup")

async def is_admin(bot: Bot, chat_id: int, user_id: int) -> bool:
    try:
        member = await bot.get_chat_member(chat_id, user_id)
        return member.status in ("creator", "administrator")
    except Exception:
        return False

def leaderboard(game: Game) -> str:
    if not game.scores:
        return "Пока никто не набрал баллы."
    ordered = sorted(game.scores.items(), key=lambda item: (-item[1], game.names.get(item[0], "")))
    lines = ["🏆 **Текущий рейтинг**"]
    for place, (uid, score) in enumerate(ordered, 1):
        lines.append(f"{place}. {game.names.get(uid, 'Игрок')} — **{score}**")
    return "\n".join(lines)

def keyboard(question_index: int, answers: list) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"{chr(65+i)}. {answer}", callback_data=f"ans:{question_index}:{i}")]
        for i, answer in enumerate(answers)
    ])

async def close_question(bot: Bot, game: Game):
    if not game.active or not game.accepting:
        return
    game.accepting = False
    q = QUESTIONS[game.question_index]
    correct = q["correct"]
    for uid, answer in game.answers.items():
        if answer == correct:
            game.scores[uid] = game.scores.get(uid, 0) + 1
    try:
        await bot.edit_message_reply_markup(
            chat_id=game.chat_id,
            message_id=game.question_message_id,
            reply_markup=None
        )
    except TelegramBadRequest:
        pass
    correct_text = q["a"][correct]
    await bot.send_message(
        game.chat_id,
        f"⏰ Время! Правильный ответ: **{chr(65+correct)}. {correct_text}**\n"
        f"_{q['explain']}_\n\n{leaderboard(game)}",
        parse_mode="Markdown"
    )

async def timer(bot: Bot, game: Game):
    await asyncio.sleep(QUESTION_SECONDS)
    await close_question(bot, game)

async def send_question(bot: Bot, game: Game):
    if game.question_index >= len(QUESTIONS) - 1:
        game.active = False
        await bot.send_message(game.chat_id, "🎉 Квиз завершён!\n\n" + leaderboard(game), parse_mode="Markdown")
        return
    game.question_index += 1
    game.answers = {}
    game.accepting = True
    q = QUESTIONS[game.question_index]
    text = (
        f"🎬 **Вопрос {game.question_index + 1}/{len(QUESTIONS)}** · _{q['series']}_\n\n"
        f"{q['q']}\n\n"
        f"⏳ На ответ: {QUESTION_SECONDS} секунд. Выбирайте вариант кнопкой!"
    )
    sent = await bot.send_message(
        game.chat_id, text,
        reply_markup=keyboard(game.question_index, q["a"]),
        parse_mode="Markdown"
    )
    game.question_message_id = sent.message_id
    game.timer_task = asyncio.create_task(timer(bot, game))

async def cmd_start(message: Message):
    await message.answer(
        "Привет! Я ведущий вашего сериального квиза 🎬\n\n"
        "Добавьте меня в общую группу. В группе участники пишут /join, "
        "а администратор запускает игру командой /startquiz.\n\n"
        "Команды: /join, /startquiz, /next, /score, /stop"
    )

async def cmd_join(message: Message):
    if not is_group(message):
        await message.answer("Для участия откройте общую группу с квизом и напишите там /join.")
        return
    game = games.get(message.chat.id)
    if not game:
        game = Game(chat_id=message.chat.id, host_id=message.from_user.id)
        games[message.chat.id] = game
    uid = message.from_user.id
    game.names[uid] = message.from_user.full_name
    game.scores.setdefault(uid, 0)
    await message.answer(f"🙋 {message.from_user.full_name} в игре! Участников: {len(game.names)}")

async def cmd_startquiz(message: Message, bot: Bot):
    if not is_group(message):
        await message.answer("Запустить игру можно в общей группе.")
        return
    if not await is_admin(bot, message.chat.id, message.from_user.id):
        await message.answer("Запустить игру может администратор группы.")
        return
    game = games.get(message.chat.id)
    if not game or not game.names:
        await message.answer("Сначала пусть все участники напишут /join.")
        return
    if game.active:
        await message.answer("Игра уже идёт.")
        return
    game.active = True
    game.question_index = -1
    game.scores = {uid: 0 for uid in game.names}
    await message.answer(f"🎉 Начинаем! Игроков: {len(game.names)}. Всего вопросов: {len(QUESTIONS)}.")
    await send_question(bot, game)

async def cmd_next(message: Message, bot: Bot):
    game = games.get(message.chat.id)
    if not game or not game.active:
        await message.answer("Сейчас нет активной игры.")
        return
    if not await is_admin(bot, message.chat.id, message.from_user.id):
        await message.answer("Следующий вопрос может открыть администратор группы.")
        return
    if game.accepting:
        await message.answer("Сначала дождитесь окончания таймера текущего вопроса.")
        return
    if game.timer_task and not game.timer_task.done():
        game.timer_task.cancel()
    await send_question(bot, game)

async def cmd_score(message: Message):
    game = games.get(message.chat.id)
    if not game:
        await message.answer("Игра ещё не создана. Участники могут написать /join.")
        return
    await message.answer(leaderboard(game), parse_mode="Markdown")

async def cmd_stop(message: Message, bot: Bot):
    game = games.get(message.chat.id)
    if not game or not game.active:
        await message.answer("Активной игры нет.")
        return
    if not await is_admin(bot, message.chat.id, message.from_user.id):
        await message.answer("Остановить игру может администратор группы.")
        return
    game.active = False
    game.accepting = False
    if game.timer_task and not game.timer_task.done():
        game.timer_task.cancel()
    await message.answer("Игра остановлена.\n\n" + leaderboard(game), parse_mode="Markdown")

async def on_answer(callback: CallbackQuery, bot: Bot):
    try:
        _, q_index, answer_index = callback.data.split(":")
        q_index, answer_index = int(q_index), int(answer_index)
    except Exception:
        await callback.answer("Не удалось распознать ответ.", show_alert=True)
        return
    game = games.get(callback.message.chat.id)
    if not game or not game.active or not game.accepting or q_index != game.question_index:
        await callback.answer("Время вышло или вопрос уже закрыт.", show_alert=True)
        return
    uid = callback.from_user.id
    if uid not in game.names:
        game.names[uid] = callback.from_user.full_name
        game.scores.setdefault(uid, 0)
    if uid in game.answers:
        await callback.answer("Ответ уже принят — изменить его нельзя.", show_alert=True)
        return
    game.answers[uid] = answer_index
    await callback.answer("Ответ принят! 🤫")
    await bot.send_message(
        game.chat_id,
        f"✅ Ответ от {callback.from_user.full_name} принят.",
        disable_notification=True
    )

async def main():
    bot = Bot(TOKEN)
    dp = Dispatcher()
    dp.message.register(cmd_start, Command("start"))
    dp.message.register(cmd_join, Command("join"))
    dp.message.register(cmd_startquiz, Command("startquiz"))
    dp.message.register(cmd_next, Command("next"))
    dp.message.register(cmd_score, Command("score"))
    dp.message.register(cmd_stop, Command("stop"))
    dp.callback_query.register(on_answer, F.data.startswith("ans:"))
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())
