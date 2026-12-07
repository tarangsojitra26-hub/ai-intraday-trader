import os
import asyncio
import logging
import yfinance as yf
import pandas as pd
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

TOKEN = os.getenv("BOT_TOKEN")

logging.basicConfig(level=logging.INFO)

NIFTY50 = [
"RELIANCE","HDFCBANK","ICICIBANK","SBIN","INFY",
"TCS","ITC","LT","AXISBANK","KOTAKBANK",
"BHARTIARTL","TATAMOTORS","TATASTEEL","HINDALCO",
"ONGC","NTPC","POWERGRID","COALINDIA","M&M",
"MARUTI","SUNPHARMA","DRREDDY","CIPLA","WIPRO",
"HCLTECH","TECHM","BAJFINANCE","BAJAJFINSV",
"ADANIENT","ADANIPORTS","ULTRACEMCO","GRASIM",
"JSWSTEEL","TITAN","ASIANPAINT","NESTLEIND",
"BRITANNIA","HINDUNILVR","TATACONSUM","APOLLOHOSP",
"BEL","TRENT","SHRIRAMFIN","ETERNAL","JIOFIN",
"INDUSINDBK","SBILIFE","HDFCLIFE","EICHERMOT","BAJAJ-AUTO"
]

def analyse(symbol):
try:
data = yf.Ticker(symbol + ".NS").history(
period="5d", interval="5m"
)

    if len(data) < 30:
        return None

    close = data["Close"]
    volume = data["Volume"]

    ema9 = close.ewm(span=9).mean()
    ema21 = close.ewm(span=21).mean()

    delta = close.diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = -delta.clip(upper=0).rolling(14).mean()
    rs = gain / loss.replace(0, float("nan"))
    rsi = 100 - (100 / (1 + rs))

    price = float(close.iloc[-1])
    current_rsi = float(rsi.iloc[-1])
    avg_volume = float(volume.iloc[-21:-1].mean())
    current_volume = float(volume.iloc[-1])

    if avg_volume <= 0:
        return None

    volume_ratio = current_volume / avg_volume

    if (
        ema9.iloc[-1] > ema21.iloc[-1]
        and 50 < current_rsi < 70
        and volume_ratio > 1.2
    ):
        return {
            "symbol": symbol,
            "side": "BUY",
            "price": price,
            "sl": price * 0.99,
            "t1": price * 1.015,
            "t2": price * 1.025,
            "score": volume_ratio
        }

    if (
        ema9.iloc[-1] < ema21.iloc[-1]
        and 30 < current_rsi < 50
        and volume_ratio > 1.2
    ):
        return {
            "symbol": symbol,
            "side": "SELL",
            "price": price,
            "sl": price * 1.01,
            "t1": price * 0.985,
            "t2": price * 0.975,
            "score": volume_ratio
        }

except Exception as e:
    logging.warning("%s: %s", symbol, e)

return None

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
await update.message.reply_text(
"🤖 AI INTRADAY TRADER\n\n"
"Welcome!\n\n"
"/scan - Scan NIFTY 50 stocks\n"
"/help - Help"
)

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
await update.message.reply_text(
"Available commands:\n"
"/start - Start bot\n"
"/scan - Find intraday setups"
)

async def scan(update: Update, context: ContextTypes.DEFAULT_TYPE):
msg = await update.message.reply_text(
"🔍 NIFTY 50 scanning started..."
)

loop = asyncio.get_running_loop()

tasks = [
    loop.run_in_executor(None, analyse, stock)
    for stock in NIFTY50
]

results = await asyncio.gather(*tasks)
results = [r for r in results if r is not None]

results.sort(key=lambda x: x["score"], reverse=True)
results = results[:5]

if not results:
    await msg.edit_text(
        "No qualifying setups found.\n"
        "Try again during market hours."
    )
    return

text = "📊 AI INTRADAY TOP 5\n\n"

for item in results:
    text += (
        f"📌 {item['symbol']}\n"
        f"Signal: {item['side']}\n"
        f"Entry: ₹{item['price']:.2f}\n"
        f"Stop Loss: ₹{item['sl']:.2f}\n"
        f"Target 1: ₹{item['t1']:.2f}\n"
        f"Target 2: ₹{item['t2']:.2f}\n"
        "-------------------\n"
    )

text += (
    "\n⚠️ Educational scanner only. "
    "Verify prices and signals before trading."
)

await msg.edit_text(text)

def main():
if not TOKEN:
raise RuntimeError("BOT_TOKEN is missing")

app = Application.builder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("help", help_command))
app.add_handler(CommandHandler("scan", scan))

print("AI INTRADAY TRADER started")
app.run_polling()

if __name__ == "__main__":
    main()
