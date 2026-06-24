import os
import json
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

PAGE_ACCESS_TOKEN = os.environ.get("PAGE_ACCESS_TOKEN", "")
VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN", "greek_yogurt_bot_2024")
QR_IMAGE_URL = os.environ.get("QR_IMAGE_URL", "https://your-qr-image-url.jpg")
BANK_ACCOUNT = os.environ.get("BANK_ACCOUNT", "xxx-x-xxxxx-x ธนาคาร... ชื่อ...")

PRICES = {
    "plain":     {"S": 49,  "M": 130, "L": 290, "1kg": 550},
    "spirulina": {"S": 59,  "M": 150, "L": 330, "1kg": 590},
    "blueberry": {"S": 69,  "M": 170, "L": 380, "1kg": 690},
    "berry":     {"S": 69,  "M": 170, "L": 380, "1kg": 690},
    "biscoff":   {"S": 69,  "M": 170, "L": 380, "1kg": 690},
}

FLAVOR_NAMES = {
    "plain":     "รสธรรมชาติ (Plain)",
    "spirulina": "สาหร่ายสีฟ้า (Blue Spirulina)",
    "blueberry": "บลูเบอร์รี่",
    "berry":     "เบอร์รี่เลิฟเว่อ",
    "biscoff":   "บิสคอฟคาราเมล",
}

SIZE_LABELS = {
    "S": "S 70g",
    "M": "M 200g",
    "L": "L 500g",
    "1kg": "1kg",
}

sessions = {}

def get_session(sender_id):
    if sender_id not in sessions:
        sessions[sender_id] = {"step": "start", "order": {}}
    return sessions[sender_id]

def reset_session(sender_id):
    sessions[sender_id] = {"step": "start", "order": {}}

def send_message(sender_id, text):
    url = f"https://graph.facebook.com/v18.0/me/messages?access_token={PAGE_ACCESS_TOKEN}"
    payload = {"recipient": {"id": sender_id}, "message": {"text": text}}
    requests.post(url, json=payload)

def send_buttons(sender_id, text, buttons):
    url = f"https://graph.facebook.com/v18.0/me/messages?access_token={PAGE_ACCESS_TOKEN}"
    btns = [{"type": "postback", "title": b["title"], "payload": b["payload"]} for b in buttons[:3]]
    payload = {
        "recipient": {"id": sender_id},
        "message": {
            "attachment": {
                "type": "template",
                "payload": {
                    "template_type": "button",
                    "text": text,
                    "buttons": btns
                }
            }
        }
    }
    requests.post(url, json=payload)

def send_quick_replies(sender_id, text, replies):
    url = f"https://graph.facebook.com/v18.0/me/messages?access_token={PAGE_ACCESS_TOKEN}"
    qr = [{"content_type": "text", "title": r["title"], "payload": r["payload"]} for r in replies[:11]]
    payload = {
        "recipient": {"id": sender_id},
        "message": {"text": text, "quick_replies": qr}
    }
    requests.post(url, json=payload)

def send_image(sender_id, image_url):
    url = f"https://graph.facebook.com/v18.0/me/messages?access_token={PAGE_ACCESS_TOKEN}"
    payload = {
        "recipient": {"id": sender_id},
        "message": {
            "attachment": {
                "type": "image",
                "payload": {"url": image_url, "is_reusable": True}
            }
        }
    }
    requests.post(url, json=payload)

def handle_step(sender_id, text, payload=None):
    session = get_session(sender_id)
    step = session["step"]
    msg = (payload or text or "").strip()

    if msg.lower() in ["สวัสดี", "hello", "hi", "สั่ง", "สั่งสินค้า", "order", "start", "เริ่ม"]:
        reset_session(sender_id)
        session = get_session(sender_id)
        step = "start"

    if step == "start":
        session["step"] = "flavor"
        send_quick_replies(sender_id,
            "สวัสดีค่ะ! ยินดีต้อนรับสู่ร้าน Greek Yogurt 🥛\nเลือกรสชาติที่ต้องการได้เลยค่ะ",
            [
                {"title": "รสธรรมชาติ",    "payload": "FLAVOR_plain"},
                {"title": "Blue Spirulina", "payload": "FLAVOR_spirulina"},
                {"title": "บลูเบอร์รี่",    "payload": "FLAVOR_blueberry"},
                {"title": "เบอร์รี่เลิฟเว่อ","payload": "FLAVOR_berry"},
                {"title": "บิสคอฟคาราเมล", "payload": "FLAVOR_biscoff"},
            ]
        )

    elif step == "flavor" and msg.startswith("FLAVOR_"):
        flavor = msg.replace("FLAVOR_", "")
        session["order"]["flavor"] = flavor
        session["order"]["flavor_name"] = FLAVOR_NAMES.get(flavor, flavor)
        session["step"] = "size"
        prices = PRICES[flavor]
        send_quick_replies(sender_id,
            f"เลือกขนาดได้เลยค่ะ ({FLAVOR_NAMES[flavor]})",
            [
                {"title": f"S 70g — {prices['S']} บาท",    "payload": "SIZE_S"},
                {"title": f"M 200g — {prices['M']} บาท",   "payload": "SIZE_M"},
                {"title": f"L 500g — {prices['L']} บาท",   "payload": "SIZE_L"},
                {"title": f"1kg — {prices['1kg']} บาท",    "payload": "SIZE_1kg"},
            ]
        )

    elif step == "size" and msg.startswith("SIZE_"):
        size = msg.replace("SIZE_", "")
        session["order"]["size"] = size
        session["step"] = "qty"
        send_quick_replies(sender_id,
            "ต้องการกี่ถ้วยคะ?",
            [{"title": str(i), "payload": f"QTY_{i}"} for i in range(1, 11)]
        )

    elif step == "qty" and msg.startswith("QTY_"):
        qty = int(msg.replace("QTY_", ""))
        session["order"]["qty"] = qty
        flavor = session["order"]["flavor"]
        size = session["order"]["size"]
        price_each = PRICES[flavor][size]
        session["order"]["total"] = price_each * qty
        session["step"] = "name"
        send_message(sender_id, "ขอบคุณค่ะ 😊\nกรุณาพิมพ์ชื่อ-นามสกุลของคุณได้เลยค่ะ")

    elif step == "name":
        session["order"]["name"] = msg
        session["step"] = "phone"
        send_message(sender_id, "ขอบคุณค่ะ\nกรุณาพิมพ์เบอร์โทรศัพท์ค่ะ")

    elif step == "phone":
        session["order"]["phone"] = msg
        session["step"] = "date"
        send_quick_replies(sender_id,
            "ต้องการรับสินค้าวันไหนคะ?",
            [
                {"title": "วันนี้",    "payload": "DATE_วันนี้"},
                {"title": "พรุ่งนี้",  "payload": "DATE_พรุ่งนี้"},
                {"title": "ระบุวันอื่น","payload": "DATE_other"},
            ]
        )

    elif step == "date":
        if msg == "DATE_other":
            session["step"] = "date_input"
            send_message(sender_id, "กรุณาพิมพ์วันที่ต้องการรับสินค้าค่ะ เช่น 25/12/2567")
        else:
            date = msg.replace("DATE_", "")
            session["order"]["date"] = date
            session["step"] = "delivery"
            send_quick_replies(sender_id,
                "รับสินค้าแบบไหนคะ?",
                [
                    {"title": "รับเองที่ร้าน", "payload": "DELIVERY_pickup"},
                    {"title": "จัดส่ง",         "payload": "DELIVERY_delivery"},
                ]
            )

    elif step == "date_input":
        session["order"]["date"] = msg
        session["step"] = "delivery"
        send_quick_replies(sender_id,
            "รับสินค้าแบบไหนคะ?",
            [
                {"title": "รับเองที่ร้าน", "payload": "DELIVERY_pickup"},
                {"title": "จัดส่ง",         "payload": "DELIVERY_delivery"},
            ]
        )

    elif step == "delivery":
        if msg == "DELIVERY_delivery":
            session["order"]["delivery"] = "จัดส่ง"
            session["step"] = "address"
            send_message(sender_id, "กรุณาพิมพ์ที่อยู่สำหรับจัดส่งค่ะ")
        else:
            session["order"]["delivery"] = "รับเองที่ร้าน"
            session["order"]["address"] = "-"
            finish_order(sender_id, session)

    elif step == "address":
        session["order"]["address"] = msg
        finish_order(sender_id, session)

    else:
        send_message(sender_id, "พิมพ์ 'สั่ง' เพื่อเริ่มสั่งสินค้าใหม่ได้เลยค่ะ 😊")

def finish_order(sender_id, session):
    o = session["order"]
    summary = f"""✅ สรุปออเดอร์ของคุณค่ะ
━━━━━━━━━━━━━━━
🧴 สินค้า: {o['flavor_name']}
📦 ขนาด: {SIZE_LABELS.get(o['size'], o['size'])}
🔢 จำนวน: {o['qty']} ถ้วย
💰 ราคารวม: {o['total']:,} บาท
━━━━━━━━━━━━━━━
👤 ชื่อ: {o['name']}
📱 เบอร์: {o['phone']}
📅 วันรับ: {o['date']}
🚚 วิธีรับ: {o['delivery']}
📍 ที่อยู่: {o['address']}
━━━━━━━━━━━━━━━
กรุณาโอนเงินมาที่ค่ะ
🏦 {BANK_ACCOUNT}
ยอด {o['total']:,} บาท

แนบสลิปมาในช่องแชทนี้ได้เลยนะคะ
ขอบคุณที่ใช้บริการค่ะ 🙏"""

    send_message(sender_id, summary)
    send_image(sender_id, QR_IMAGE_URL)
    reset_session(sender_id)

@app.route("/webhook", methods=["GET"])
def verify():
    if request.args.get("hub.verify_token") == VERIFY_TOKEN:
        return request.args.get("hub.challenge")
    return "Verification failed", 403

@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.get_json()
    if data.get("object") == "page":
        for entry in data.get("entry", []):
            for event in entry.get("messaging", []):
                sender_id = event["sender"]["id"]
                text = None
                payload = None
                if "message" in event:
                    text = event["message"].get("text", "")
                    if "quick_reply" in event["message"]:
                        payload = event["message"]["quick_reply"].get("payload")
                elif "postback" in event:
                    payload = event["postback"].get("payload")
                handle_step(sender_id, text, payload)
    return jsonify({"status": "ok"})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
