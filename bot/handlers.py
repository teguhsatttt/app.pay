
import json, asyncio, time
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes
from helpers.pricing import clamp, price_total, amount_with_unique, estimate_end_date
from helpers.orderkuota import OrderKuotaProvider
from helpers.qris_template import build_qris_code
from repo import orders, payments, audit

CFG = json.load(open("config.json","r",encoding="utf-8"))
UI = json.load(open("ui.json","r",encoding="utf-8"))

provider = OrderKuotaProvider(
    base_url=CFG["provider"]["base_url"],
    username=CFG["provider"]["auth"]["username"],
    token=CFG["provider"]["auth"]["token"],
    merchant=CFG["provider"].get("merchant"),
    create_path=CFG["provider"]["paths"]["create"],
    status_path=CFG["provider"]["paths"]["status"],
    qr_send_field=CFG["provider"].get("qr_send_field","qris"),
    amount_as_string=CFG["provider"].get("amount_as_string", True)
)

def fmt_rp(x:int)->str: return "Rp" + f"{x:,}".replace(",", ".")

def keyboard(m:int):
    m = clamp(m)
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(UI["buttons"]["minus"], callback_data=f"m:{m-1}"),
         InlineKeyboardButton(f"{m} {UI['buttons']['unit']}", callback_data="noop"),
         InlineKeyboardButton(UI["buttons"]["plus"], callback_data=f"m:{m+1}")],
        [InlineKeyboardButton(UI["buttons"]["cancel"], callback_data="cancel"),
         InlineKeyboardButton(UI["buttons"]["continue"], callback_data=f"pay:{m}")]
    ])

def render_summary(m:int)->str:
    total = price_total(CFG["pricing"]["price_per_month"], m)
    return (f"{UI['texts']['headline']}\n{UI['texts']['start_price']}\n{UI['texts']['prompt_choose']}\n\n" +
            UI["texts"]["summary_template"].format(months=m, end_date=estimate_end_date(m), total_formatted=fmt_rp(total)))

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_chat.send_message(render_summary(1), reply_markup=keyboard(1))

async def callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    data = q.data
    if data == "cancel":
        await q.edit_message_text("Dibatalkan."); return
    if data.startswith("m:"):
        m = clamp(int(data.split(":")[1]))
        await q.edit_message_text(render_summary(m), reply_markup=keyboard(m)); return
    if data.startswith("pay:"):
        m = clamp(int(data.split(":")[1]))
        user_id = q.from_user.id
        amount = amount_with_unique(CFG["pricing"]["price_per_month"], m)
        # Bangun qris lokal (kalau vendor butuh kita kirim sebagai field qris)
        local_qris = build_qris_code(CFG["provider"].get("codeqr",""))
        create = provider.create_payment(amount, local_qris, note=f"VIP {m}m user {user_id}")
        key, qr_from_provider = OrderKuotaProvider.extract_key_and_qr(create)
        ref = f"ORD-{user_id}-{m}m"
        orders.save(ref, {"ref":ref, "user_id":user_id, "months":m, "amount":amount, "key":key, "qr":qr_from_provider, "resp":create})
        caption = f"Nominal unik: {amount}\nKey: {key or '-'}"
        if qr_from_provider:
            await q.edit_message_caption(caption=caption)
        else:
            await q.edit_message_text(caption)

        async def poll(_):
            deadline = time.time() + int(CFG["order"]["window_sec"])
            while time.time() < deadline:
                st = provider.cek_status(key)
                if OrderKuotaProvider.is_paid(st):
                    payments.save(ref, {"status": st})
                    audit.log("payment_matched", order_ref=ref, user_id=user_id)
                    await context.bot.send_message(q.message.chat_id, "Pembayaran sukses. Admin akan memproses akses.")
                    return
                await asyncio.sleep(int(CFG["order"]["poll_interval_sec"]))
            await context.bot.send_message(q.message.chat_id, "Pembayaran belum match sampai timeout.")

        context.job_queue.run_once(lambda c: context.application.create_task(poll(c)), when=0)
