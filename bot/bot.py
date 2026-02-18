import os
from urllib.parse import urlencode

import httpx
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

load_dotenv()

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
BACKEND_API_URL = os.getenv("BACKEND_API_URL", "http://localhost:8000").rstrip("/")


def endpoint(path: str, params: dict[str, str | int] | None = None) -> str:
    if not params:
        return f"{BACKEND_API_URL}{path}"
    return f"{BACKEND_API_URL}{path}?{urlencode(params)}"


async def fetch_json(url: str) -> dict:
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(url)
        response.raise_for_status()
        return response.json()


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "EntryBee bot commands:\n"
        "/count <event_id>\n"
        "/absent <event_id>\n"
        "/last <event_id> <n>"
    )


async def count_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if len(context.args) < 1:
        await update.message.reply_text("Usage: /count <event_id>")
        return
    event_id = context.args[0]
    try:
        data = await fetch_json(endpoint("/api/stats", {"event_id": event_id}))
        await update.message.reply_text(
            f"Event: {event_id}\n"
            f"Checked in: {data['total_checked_in']}\n"
            f"Roster: {data['total_roster']}\n"
            f"Absent: {data['absent_count']}"
        )
    except Exception as exc:
        await update.message.reply_text(f"Failed to fetch count: {exc}")


async def absent_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if len(context.args) < 1:
        await update.message.reply_text("Usage: /absent <event_id>")
        return
    event_id = context.args[0]
    try:
        data = await fetch_json(endpoint("/api/absent", {"event_id": event_id}))
        if data.get("message"):
            await update.message.reply_text(f"{data['message']}")
            return

        students = data.get("absent_students", [])
        if not students:
            await update.message.reply_text("No absent students.")
            return

        lines = [f"{s['student_id']}" + (f" - {s.get('name')}" if s.get("name") else "") for s in students]
        await update.message.reply_text("Absent:\n" + "\n".join(lines[:50]))
    except Exception as exc:
        await update.message.reply_text(f"Failed to fetch absent list: {exc}")


async def last_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if len(context.args) < 1:
        await update.message.reply_text("Usage: /last <event_id> <n>")
        return
    event_id = context.args[0]
    n = 10
    if len(context.args) >= 2:
        try:
            n = max(1, min(int(context.args[1]), 50))
        except ValueError:
            await update.message.reply_text("n must be a number")
            return
    try:
        data = await fetch_json(endpoint("/api/last", {"event_id": event_id, "n": n}))
        scans = data.get("scans", [])
        if not scans:
            await update.message.reply_text("No scans yet.")
            return
        lines = [
            f"{scan['timestamp']} | {scan['student_id']} | {scan['status']}"
            for scan in scans
        ]
        await update.message.reply_text("Recent scans:\n" + "\n".join(lines))
    except Exception as exc:
        await update.message.reply_text(f"Failed to fetch last scans: {exc}")


def main() -> None:
    if not BOT_TOKEN:
        raise RuntimeError("Missing TELEGRAM_BOT_TOKEN in .env")

    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("count", count_cmd))
    app.add_handler(CommandHandler("absent", absent_cmd))
    app.add_handler(CommandHandler("last", last_cmd))
    app.run_polling()


if __name__ == "__main__":
    main()
