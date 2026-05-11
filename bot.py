import asyncio
import logging
from datetime import datetime, timedelta
import pytz

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage

from apscheduler.schedulers.asyncio import AsyncIOScheduler

import database as db
from config import BOT_TOKEN, TIMEZONE

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)

bot = Bot(token=BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)
scheduler = AsyncIOScheduler(timezone=TIMEZONE)



class AddMatch(StatesGroup):
    team1 = State()
    team2 = State()
    date = State()
    time = State()
    remind_before = State()



def main_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="⚽ Ավելացնել խաղ"), KeyboardButton(text="📋 Իմ ավելացրած խաղերը")],
            [KeyboardButton(text="🗑 Ջնջել խաղը"),  KeyboardButton(text="ℹ️ Օգնել")],
        ],
        resize_keyboard=True
    )


def cancel_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="❌ Չեղարկել")]],
        resize_keyboard=True
    )


def remind_options_keyboard():
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⏰ Մինչև 15 րոպե",  callback_data="remind_15")],
        [InlineKeyboardButton(text="⏰ Մինչև 30 րոպե",  callback_data="remind_30")],
        [InlineKeyboardButton(text="⏰ Մինչև 1 ժամ",     callback_data="remind_60")],
        [InlineKeyboardButton(text="⏰ Մինչև 3 ժամ",    callback_data="remind_180")],
        [InlineKeyboardButton(text="⏰ Մինչև 1 օր",    callback_data="remind_1440")],
    ])
    return kb



@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    db.init_user(message.from_user.id)
    await message.answer(
        f"👋 Բարև, <b>{message.from_user.first_name}</b>!\n\n"
        "🏟 Ես — <b>Football Reminder Bot</b> Եմ.\n"
        "Ես քեզ կհիշացնեմ գալիք ֆուտբոլային հանդիպումների մասին!\n\n"
        "📌 Ինչ եմ ես հասկանում:\n"
        "• Ավելացնել խաղերը ձեր ընտած օրով և ժամանակով\n"
        "• Հիշացնել մինչև 15 րոպե / 1 ժամ / 1 օր մինչև խաղի սկսելը\n"
        "• Քո ընտրած խաղերի քանակը ցույց տալ\n\n"
        "Нажми <b>«⚽ Ավելացրեք որևէ խաղ»</b>, որպեսզի սկսենք!",
        parse_mode="HTML",
        reply_markup=main_keyboard()
    )


@dp.message(Command("help"))
@dp.message(F.text == "ℹ️ Օգնել")
async def cmd_help(message: types.Message):
    await message.answer(
        "📖 <b>Ինչպես օգտվել բոտից:</b>\n\n"
        "1️⃣ Нажми <b>⚽ Ավելացնել խաղ</b>\n"
        "2️⃣ Գրի առաջին թիմի անունը \n"
        "3️⃣ Գրի երկրորդ թիմի անունը \n"
        "4️⃣ Գրի ամիս ամսաթիվը այս ֆորմատով <code>ՕՕ.ԱԱ.ՏՏՏՏ</code>\n"
        "   Например: <code>25.06.2025</code>\n"
        "5️⃣ Գրի ժամանակը այս ֆորմատով <code>ԺԺ:ՐՐ</code>\n"
        "   Օրինակ: <code>20:00</code>\n"
        "6️⃣ Ընտրի քանի րոպե շուտ քեզ զգուշացնեմ\n\n"
        "📋 <b>Իմ խաղերը</b> — Իմ ավելացրած խաղերի քանակը\n"
        "🗑 <b>Ջնջել խաղը</b> — Ջնջել խաղը ցանկից\n\n"
        "⚠️ Ժամանակը ցույց է տալիս Երևանի ժամանակով (UTC+3)",
        parse_mode="HTML",
        reply_markup=main_keyboard()
    )



@dp.message(F.text == "⚽ Ավելացնել խաղ")
async def add_match_start(message: types.Message, state: FSMContext):
    await state.set_state(AddMatch.team1)
    await message.answer(
        "🏠 Գրի <b>առաջին թիմի անունը</b> (տերերը մարզադաշտի):\n"
        "Օրինակ: <code>Արսենալ</code>",
        parse_mode="HTML",
        reply_markup=cancel_keyboard()
    )


@dp.message(AddMatch.team1)
async def add_match_team1(message: types.Message, state: FSMContext):
    if message.text == "❌ Չեղարկել":
        await state.clear()
        await message.answer("❌ Չեղարկվել է.", reply_markup=main_keyboard())
        return

    await state.update_data(team1=message.text.strip())
    await state.set_state(AddMatch.team2)
    await message.answer(
        f"✅ Առաջին թիմը: <b>{message.text.strip()}</b>\n\n"
        "✈️ Գրի <b>Երկրորդ թիմի անունը</b> (гостей):",
        parse_mode="HTML"
    )


@dp.message(AddMatch.team2)
async def add_match_team2(message: types.Message, state: FSMContext):
    if message.text == "❌ Չեղարկել":
        await state.clear()
        await message.answer("❌ Չեղարկվել է.", reply_markup=main_keyboard())
        return

    await state.update_data(team2=message.text.strip())
    await state.set_state(AddMatch.date)
    await message.answer(
        f"✅ Երկրորդ թիմը: <b>{message.text.strip()}</b>\n\n"
        "📅  Գրի ամիս ամսաթիվը այս ֆորմատով <code>ՕՕ.ԱԱ.ՏՏՏՏ</code>:\n"
        "Օրինակ: <code>25.06.2025</code>",
        parse_mode="HTML"
    )


@dp.message(AddMatch.date)
async def add_match_date(message: types.Message, state: FSMContext):
    if message.text == "❌ Չեղարկել":
        await state.clear()
        await message.answer("❌ Չեղարկվել է.", reply_markup=main_keyboard())
        return

    try:
        date_obj = datetime.strptime(message.text.strip(), "%d.%m.%Y").date()
        if date_obj < datetime.now(pytz.timezone(TIMEZONE)).date():
            await message.answer("⚠️ Այս ամսաթիվը արդեն անցել է! Գրի որևէ խաղ, որը դեռ չի կայացել")
            return
        await state.update_data(date=message.text.strip())
        await state.set_state(AddMatch.time)
        await message.answer(
            f"✅ Ժամանակ: <b>{message.text.strip()}</b>\n\n"
            "🕐 Գրի խաղի սկսելու ժամանակը այս ֆորմատով <code>ԺԺ:ԱԱ</code>:\n"
            "Օրինակ: <code>20:00</code>",
            parse_mode="HTML"
        )
    except ValueError:
        await message.answer(
            "❌ Սխալ!\n"
            "Գրեք այս ֆորմատով <code>ՕՕ.ԱԱ.ՏՏՏՏ</code>, Օրինակ: <code>25.06.2025</code>",
            parse_mode="HTML"
        )


@dp.message(AddMatch.time)
async def add_match_time(message: types.Message, state: FSMContext):
    if message.text == "❌ Չեղարկել":
        await state.clear()
        await message.answer("❌ Չեղարկված է.", reply_markup=main_keyboard())
        return

    try:
        time_obj = datetime.strptime(message.text.strip(), "%H:%M").time()
        await state.update_data(time=message.text.strip())
        await state.set_state(AddMatch.remind_before)
        data = await state.get_data()
        await message.answer(
            f"✅ Время: <b>{message.text.strip()}</b>\n\n"
            f"⚽ Матч: <b>{data['team1']} vs {data['team2']}</b>\n"
            f"📅 Дата: <b>{data['date']} в {message.text.strip()}</b>\n\n"
            "⏰ Երբ ձեզ զգուշացնեմ?",
            parse_mode="HTML",
            reply_markup=remind_options_keyboard()
        )
    except ValueError:
        await message.answer(
            "❌ Սխալ!\n"
            "Գրեք այս ֆորմատով <code>ԺԺ:ՐՐ</code>, Օրինակ: <code>20:00</code>",
            parse_mode="HTML"
        )


@dp.callback_query(F.data.startswith("remind_"), AddMatch.remind_before)
async def add_match_remind(callback: types.CallbackQuery, state: FSMContext):
    minutes = int(callback.data.split("_")[1])
    data = await state.get_data()

    tz = pytz.timezone(TIMEZONE)
    match_dt_str = f"{data['date']} {data['time']}"
    match_dt = tz.localize(datetime.strptime(match_dt_str, "%d.%m.%Y %H:%M"))
    remind_dt = match_dt - timedelta(minutes=minutes)

    now = datetime.now(tz)
    if remind_dt <= now:
        await callback.message.answer(
            "⚠️ Ժամանակը արդեն անցել է!\n"
            "Ընտրեք ուրիշ ինտերվալ.",
            reply_markup=remind_options_keyboard()
        )
        await callback.answer()
        return

    match_id = db.add_match(
        user_id=callback.from_user.id,
        team1=data["team1"],
        team2=data["team2"],
        match_dt=match_dt.isoformat(),
        remind_dt=remind_dt.isoformat(),
        remind_minutes=minutes
    )

    # Планируем напоминание
    schedule_reminder(match_id, callback.from_user.id, data["team1"], data["team2"], match_dt, remind_dt)

    remind_text = format_remind_text(minutes)
    await callback.message.answer(
        f"✅ <b>Խաղը ավելացվել է!</b>\n\n"
        f"⚽ <b>{data['team1']} vs {data['team2']}</b>\n"
        f"📅 {data['date']} в {data['time']}\n"
        f"🔔 Հիշացնում եմ {remind_text}",
        parse_mode="HTML",
        reply_markup=main_keyboard()
    )
    await state.clear()
    await callback.answer("✅ Խաղը պահպանվել է!")



@dp.message(F.text == "📋 Իմ ավելացված խաղերը")
async def list_matches(message: types.Message):
    matches = db.get_user_matches(message.from_user.id)
    if not matches:
        await message.answer(
            "📭 Դու չունես ավելացված խաղեր.\n"
            "Нажми <b>⚽ Ավելացնել խաղ</b>, Որպեսզի ավելացնել!",
            parse_mode="HTML",
            reply_markup=main_keyboard()
        )
        return

    tz = pytz.timezone(TIMEZONE)
    now = datetime.now(tz)
    text = "📋 <b>Քո խաղերը:</b>\n\n"

    for i, m in enumerate(matches, 1):
        match_dt = datetime.fromisoformat(m["match_dt"])
        if match_dt.tzinfo is None:
            match_dt = tz.localize(match_dt)

        status = "✅" if match_dt > now else "🏁"
        remind_text = format_remind_text(m["remind_minutes"])
        text += (
            f"{status} <b>{i}. {m['team1']} vs {m['team2']}</b>\n"
            f"   📅 {match_dt.strftime('%d.%m.%Y в %H:%M')}\n"
            f"   🔔 Հիշացում {remind_text}\n"
            f"   🆔 ID: <code>{m['id']}</code>\n\n"
        )

    await message.answer(text, parse_mode="HTML", reply_markup=main_keyboard())



@dp.message(F.text == "🗑 Ջնջել խաղը")
async def delete_match_prompt(message: types.Message):
    matches = db.get_user_matches(message.from_user.id)
    if not matches:
        await message.answer("📭 Դուք չունեք ավելացված խաղեր, որպեսզի կարողանաք ջնջել.", reply_markup=main_keyboard())
        return

    buttons = []
    for m in matches:
        match_dt = datetime.fromisoformat(m["match_dt"])
        label = f"{m['team1']} vs {m['team2']} — {match_dt.strftime('%d.%m %H:%M')}"
        buttons.append([InlineKeyboardButton(text=f"🗑 {label}", callback_data=f"delete_{m['id']}")])

    kb = InlineKeyboardMarkup(inline_keyboard=buttons)
    await message.answer("Ընտրեք որևէ խաղ ջնջելու համար:", reply_markup=kb)


@dp.callback_query(F.data.startswith("delete_"))
async def delete_match(callback: types.CallbackQuery):
    match_id = int(callback.data.split("_")[1])
    match = db.get_match_by_id(match_id, callback.from_user.id)

    if not match:
        await callback.answer("❌ Տվյալ խաղը չի գտնվել կամ արդեն ջնջվել է!.")
        return

    db.delete_match(match_id, callback.from_user.id)

    job_id = f"match_{match_id}"
    if scheduler.get_job(job_id):
        scheduler.remove_job(job_id)

    await callback.message.answer(
        f"🗑 Матч <b>{match['team1']} vs {match['team2']}</b> удалён.",
        parse_mode="HTML",
        reply_markup=main_keyboard()
    )
    await callback.answer("✅ Ջնջվել է!")



async def send_reminder(user_id: int, match_id: int, team1: str, team2: str, match_dt: datetime):
    tz = pytz.timezone(TIMEZONE)
    now = datetime.now(tz)
    diff = match_dt - now
    minutes_left = int(diff.total_seconds() / 60)

    if minutes_left <= 0:
        time_str = "🚨 Խաղը շուտով կսկսվի!"
    elif minutes_left < 60:
        time_str = f"⏰ Խաղի սկսելուն մնացել է <b>{minutes_left} րոպե</b>!"
    elif minutes_left < 1440:
        hours = minutes_left // 60
        time_str = f"⏰  Խաղի սկսելուն մնացել է <b>{hours} Ժամ</b>!"
    else:
        days = minutes_left // 1440
        time_str = f"⏰ Խաղի սկսելուն մնացել է <b>{days} Օր(օրեր)</b>!"

    try:
        await bot.send_message(
            user_id,
            f"🔔 <b>ՀԻՇԵՑՈՒՄ ԽԱՂԻ ՄԱՍԻՆ!</b>\n\n"
            f"⚽ <b>{team1} vs {team2}</b>\n"
            f"📅 {match_dt.strftime('%d.%m.%Y в %H:%M')}\n\n"
            f"{time_str}\n\n"
            f"🏟 Մի բաց թող խաղը!",
            parse_mode="HTML"
        )
        logger.info(f"Հիշեցումը ուղարկվել է օգտատիրոջը {user_id} խաղը դիտելու համար {match_id}")
    except Exception as e:
        logger.error(f"Հիշեցման ուղարկելու սխալ: {e}")


def schedule_reminder(match_id: int, user_id: int, team1: str, team2: str,
                       match_dt: datetime, remind_dt: datetime):
    job_id = f"match_{match_id}"
    scheduler.add_job(
        send_reminder,
        trigger="date",
        run_date=remind_dt,
        args=[user_id, match_id, team1, team2, match_dt],
        id=job_id,
        replace_existing=True
    )
    logger.info(f"Հիշեցումը գրանցված է: {job_id} {remind_dt}")


def format_remind_text(minutes: int) -> str:
    if minutes == 15:   return "Մինչև 15 Րոպե"
    if minutes == 30:   return "Մինչև 30 Րոպե"
    if minutes == 60:   return "Մինչև 1 Ժամ"
    if minutes == 180:  return "Մինչև 3 Ժամ"
    if minutes == 1440: return "Մինչև 1 Օր"
    return f"Մինչև {minutes} Րոպե"



async def load_existing_reminders():
    """Восстанавливает напоминания из БД при перезапуске бота."""
    tz = pytz.timezone(TIMEZONE)
    now = datetime.now(tz)
    matches = db.get_all_future_matches(now.isoformat())
    count = 0
    for m in matches:
        remind_dt = datetime.fromisoformat(m["remind_dt"])
        match_dt  = datetime.fromisoformat(m["match_dt"])
        if remind_dt.tzinfo is None:
            remind_dt = tz.localize(remind_dt)
            match_dt  = tz.localize(match_dt)
        if remind_dt > now:
            schedule_reminder(m["id"], m["user_id"], m["team1"], m["team2"], match_dt, remind_dt)
            count += 1
    logger.info(f"Восстановлено {count} напоминаний из базы данных")



async def main():
    db.create_tables()
    scheduler.start()
    await load_existing_reminders()
    logger.info("🤖 Բոտը միացված է!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
