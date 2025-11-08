import os
import json
import pandas as pd
from datetime import datetime
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes
import asyncio
import schedule

TOKEN = os.getenv("TELEGRAM_TOKEN")
DATA_FILE = "data.json"
FOLDER = "data_pkl"

if not os.path.exists(FOLDER):
    os.makedirs(FOLDER)

if os.path.exists(DATA_FILE):
    with open(DATA_FILE, "r") as f:
        data = json.load(f)
else:
    data = {}

def simpan_data():
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)

def tambah_kegiatan(user, teks):
    waktu = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    tanggal = datetime.now().strftime("%Y-%m-%d")
    bulan = datetime.now().strftime("%m")

    if user not in data:
        data[user] = []
    data[user].append({"tanggal": tanggal, "jam": waktu[-8:], "kegiatan": teks, "bulan": bulan})
    simpan_data()

def buat_excel(user):
    df = pd.DataFrame(data.get(user, []))
    if df.empty:
        return None
    path_bulan = os.path.join(FOLDER, f"bulan_{datetime.now().month}.xlsx")
    df.to_excel(path_bulan, index=False)
    total_path = os.path.join(FOLDER, "rekap_keseluruhan.xlsx")
    df.to_excel(total_path, index=False)
    return path_bulan

async def kirim_rekap_harian(app, user_id):
    if user_id not in data or not data[user_id]:
        return
    hari_ini = datetime.now().strftime("%Y-%m-%d")
    kegiatan = [d for d in data[user_id] if d["tanggal"] == hari_ini]
    if not kegiatan:
        return
    teks = f"🗓 Rekap kegiatan hari ini ({hari_ini}):\n"
    for d in kegiatan:
        teks += f"• {d['jam']} — {d['kegiatan']}\n"
    await app.bot.send_message(chat_id=user_id, text=teks)
    buat_excel(user_id)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Hai! Aku bot PKL kamu.\nKirim aja kegiatanmu (contoh: 'benerin kabel'), nanti aku catat otomatis.\n\nGunakan /rekapdatahariini buat liat rekap hari ini ya!")

async def rekap_data_hari_ini(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    hari_ini = datetime.now().strftime("%Y-%m-%d")
    kegiatan = [d for d in data.get(user_id, []) if d["tanggal"] == hari_ini]
    if not kegiatan:
        await update.message.reply_text("Belum ada kegiatan hari ini.")
        return
    teks = f"🗓 Rekap kegiatan hari ini ({hari_ini}):\n"
    for d in kegiatan:
        teks += f"• {d['jam']} — {d['kegiatan']}\n"
    await update.message.reply_text(teks)

async def pesan_masuk(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    teks = update.message.text
    tambah_kegiatan(user_id, teks)
    await update.message.reply_text(f"✅ Dicatat: {teks}")

async def job_rekap(app):
    for user_id in list(data.keys()):
        await kirim_rekap_harian(app, user_id)

async def schedule_loop(app):
    schedule.every().day.at("16:00").do(lambda: asyncio.create_task(job_rekap(app)))
    while True:
        schedule.run_pending()
        await asyncio.sleep(30)

app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("rekapdatahariini", rekap_data_hari_ini))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, pesan_masuk))

async def main():
    asyncio.create_task(schedule_loop(app))
    await app.run_polling()

if _name_ == "_main_":
    asyncio.run(main())