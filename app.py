"""
app.py
נקודת הכניסה הראשית - שרת Flask שמקבל webhooks מ-WhatsApp Cloud API.
"""

import os
from flask import Flask, request, jsonify

import database as db
import handlers

app = Flask(__name__)

VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN", "changeme")
ALLOWED_NUMBERS = [
    n.strip() for n in os.environ.get("ALLOWED_NUMBERS", "").split(",") if n.strip()
]

db.init_db()


@app.route("/webhook", methods=["GET"])
def verify_webhook():
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")

    if mode == "subscribe" and token == VERIFY_TOKEN:
        return challenge, 200
    return "Verification failed", 403


@app.route("/webhook", methods=["POST"])
def receive_webhook():
    data = request.get_json(silent=True) or {}

    try:
        entry = data.get("entry", [])[0]
        change = entry.get("changes", [])[0]
        value = change.get("value", {})
        messages = value.get("messages")

        if not messages:
            # יכול להיות עדכון סטטוס הודעה (נמסר/נקרא) - מתעלמים
            return jsonify({"status": "ignored"}), 200

        message = messages[0]
        phone = message.get("from")

        if ALLOWED_NUMBERS and phone not in ALLOWED_NUMBERS:
            print(f"התקבלה הודעה ממספר לא מורשה: {phone}")
            return jsonify({"status": "ignored"}), 200

        handlers.handle_message(phone, message)

    except (IndexError, KeyError, TypeError) as e:
        print("Webhook parse error:", e, data)

    return jsonify({"status": "ok"}), 200


@app.route("/", methods=["GET"])
def health_check():
    return "Baby tracking bot is running.", 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
