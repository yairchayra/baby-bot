"""
handlers.py
לוגיקת הבוט: תפריט ראשי, ניתוב לחצנים, ניהול שיחות רב-שלביות (למשל בקשת מ"ל),
בניית סיכומים, וטיפול בעריכת הגדרות.
"""

import os
import tempfile
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import database as db
import whatsapp as wa
from excel_export import build_excel, CATEGORY_LABELS

TZ = ZoneInfo("Asia/Jerusalem")


# ---------- תפריט ראשי ----------

def send_main_menu(to):
    rows = [
        ("cat_pipi", "💦 פיפי", "רישום מהיר עם השעה"),
        ("cat_kaki", "💩 קקי", "רישום מהיר עם השעה"),
        ("cat_milk_fridge", "🍼 חלב למקרר", "בקבוק וכמות"),
        ("cat_ate_milk", "🥛 אכל חלב", "מבקבוק או מהקפאה"),
        ("cat_medicine", "💊 לקחתי כדור", "נורופן / אקמול"),
        ("cat_vitamins", "🧴 ויטמינים", "לאמא או לתינוק"),
        ("cat_milk_freeze", "🧊 חלב להקפאה", "כמות במ\"ל"),
        ("cat_summary", "📊 סיכום", "יומי / שבועי / חודשי"),
        ("cat_export", "📥 ייצוא לאקסל", "כל הנתונים כקובץ"),
        ("cat_edit", "✏️ עריכה", "שמות בקבוקים / כדורים / ויטמינים"),
    ]
    wa.send_list(
        to,
        body_text="על מה תרצה לדווח?",
        button_text="בחירה",
        rows=rows,
        section_title="דיווח מעקב תינוק",
    )


# ---------- כניסה ראשית לטיפול בהודעה ----------

def handle_message(phone, message):
    msg_type = message.get("type")

    if msg_type == "interactive":
        interactive = message["interactive"]
        if interactive.get("type") == "button_reply":
            option_id = interactive["button_reply"]["id"]
        elif interactive.get("type") == "list_reply":
            option_id = interactive["list_reply"]["id"]
        else:
            send_main_menu(phone)
            return
        route_option(phone, option_id)

    elif msg_type == "text":
        text = message["text"]["body"].strip()
        handle_text(phone, text)

    else:
        send_main_menu(phone)


# ---------- ניתוב לפי מזהה כפתור/פריט רשימה ----------

def route_option(phone, option_id):
    # --- דיווחים מיידיים ---
    if option_id == "cat_pipi":
        db.add_entry("pipi", {}, reported_by=phone)
        confirm_and_menu(phone, "💦 נרשם פיפי")
        return

    if option_id == "cat_kaki":
        db.add_entry("kaki", {}, reported_by=phone)
        confirm_and_menu(phone, "💩 נרשם קקי")
        return

    # --- חלב למקרר: בחירת בקבוק -> כמות ---
    if option_id == "cat_milk_fridge":
        bottles = db.get_setting("bottles")
        buttons = [(f"milkfridge_bottle_{b}", f"בקבוק {b}") for b in bottles[:3]]
        wa.send_buttons(phone, "איזה בקבוק?", buttons)
        return

    if option_id.startswith("milkfridge_bottle_"):
        bottle = option_id.replace("milkfridge_bottle_", "")
        db.set_state(phone, {"waiting_for": "ml", "category": "milk_fridge", "bottle": bottle})
        wa.send_text(phone, f'כמה מ"ל בבקבוק {bottle}? (שלח מספר)')
        return

    # --- אכל חלב: מקור -> (בקבוק) -> כמות ---
    if option_id == "cat_ate_milk":
        wa.send_buttons(
            phone,
            "מאיפה אכל?",
            [("atemilk_source_fridge", "מבקבוק (מקרר)"), ("atemilk_source_freezer", "מהקפאה")],
        )
        return

    if option_id == "atemilk_source_freezer":
        db.set_state(phone, {"waiting_for": "ml", "category": "ate_milk", "source": "freezer"})
        wa.send_text(phone, 'כמה מ"ל? (שלח מספר)')
        return

    if option_id == "atemilk_source_fridge":
        bottles = db.get_setting("bottles")
        buttons = [(f"atemilk_bottle_{b}", f"בקבוק {b}") for b in bottles[:3]]
        wa.send_buttons(phone, "מאיזה בקבוק?", buttons)
        return

    if option_id.startswith("atemilk_bottle_"):
        bottle = option_id.replace("atemilk_bottle_", "")
        db.set_state(phone, {"waiting_for": "ml", "category": "ate_milk", "source": "fridge", "bottle": bottle})
        wa.send_text(phone, f'כמה מ"ל מבקבוק {bottle}? (שלח מספר)')
        return

    # --- כדור ---
    if option_id == "cat_medicine":
        medicines = db.get_setting("medicines")
        buttons = [(f"medicine_{m}", m) for m in medicines[:3]]
        wa.send_buttons(phone, "איזה כדור?", buttons)
        return

    if option_id.startswith("medicine_"):
        medicine = option_id.replace("medicine_", "")
        db.add_entry("medicine", {"medicine": medicine}, reported_by=phone)
        confirm_and_menu(phone, f"💊 נרשם: {medicine}")
        return

    # --- ויטמינים ---
    if option_id == "cat_vitamins":
        targets = db.get_setting("vitamin_targets")
        buttons = [(f"vitamin_{t}", t) for t in targets[:3]]
        wa.send_buttons(phone, "ויטמינים למי?", buttons)
        return

    if option_id.startswith("vitamin_"):
        who = option_id.replace("vitamin_", "")
        db.add_entry("vitamins", {"who": who}, reported_by=phone)
        confirm_and_menu(phone, f"🧴 נרשמו ויטמינים ל{who}")
        return

    # --- חלב להקפאה ---
    if option_id == "cat_milk_freeze":
        db.set_state(phone, {"waiting_for": "ml", "category": "milk_freeze"})
        wa.send_text(phone, 'כמה מ"ל מוקפאים? (שלח מספר)')
        return

    # --- סיכום ---
    if option_id == "cat_summary":
        wa.send_buttons(
            phone,
            "איזה סיכום תרצה?",
            [("summary_daily", "יומי"), ("summary_weekly", "שבועי"), ("summary_monthly", "חודשי")],
        )
        return

    if option_id in ("summary_daily", "summary_weekly", "summary_monthly"):
        period = option_id.replace("summary_", "")
        text = build_summary(period)
        wa.send_text(phone, text)
        send_main_menu(phone)
        return

    # --- ייצוא לאקסל ---
    if option_id == "cat_export":
        export_excel(phone)
        return

    # --- עריכה ---
    if option_id == "cat_edit":
        rows = [
            ("edit_bottles", "שמות בקבוקים", ", ".join(db.get_setting("bottles"))),
            ("edit_medicines", "סוגי כדורים", ", ".join(db.get_setting("medicines"))),
            ("edit_vitamins", "יעדי ויטמינים", ", ".join(db.get_setting("vitamin_targets"))),
        ]
        wa.send_list(phone, "מה תרצה לערוך?", "בחירה", rows, section_title="עריכת הגדרות")
        return

    if option_id in ("edit_bottles", "edit_medicines", "edit_vitamins"):
        setting_key = {
            "edit_bottles": "bottles",
            "edit_medicines": "medicines",
            "edit_vitamins": "vitamin_targets",
        }[option_id]
        current = db.get_setting(setting_key)
        db.set_state(phone, {"waiting_for": "edit_list", "setting_key": setting_key})
        wa.send_text(
            phone,
            f'הרשימה הנוכחית: {", ".join(current)}\n'
            f'שלח רשימה חדשה מופרדת בפסיקים (עד 3 ערכים), למשל: A, B, C',
        )
        return

    # ברירת מחדל - לא זוהתה אפשרות
    send_main_menu(phone)


# ---------- טיפול בהודעות טקסט חופשיות (המשך שיחה רב-שלבית) ----------

def handle_text(phone, text):
    state = db.get_state(phone)

    if not state:
        send_main_menu(phone)
        return

    if state.get("waiting_for") == "ml":
        cleaned = text.replace('מ"ל', "").replace("מל", "").strip()
        try:
            ml = int("".join(ch for ch in cleaned if ch.isdigit()))
        except ValueError:
            wa.send_text(phone, 'לא הצלחתי לקרוא מספר. שלח כמות במ"ל, לדוגמה: 120')
            return

        category = state["category"]
        details = {"ml": ml}
        if category == "milk_fridge":
            details["bottle"] = state.get("bottle")
        if category == "ate_milk":
            details["source"] = state.get("source")
            if state.get("bottle"):
                details["bottle"] = state.get("bottle")

        db.add_entry(category, details, reported_by=phone)
        db.clear_state(phone)
        confirm_and_menu(phone, f'✅ נרשם: {ml} מ"ל')
        return

    if state.get("waiting_for") == "edit_list":
        new_values = [v.strip() for v in text.split(",") if v.strip()][:3]
        if not new_values:
            wa.send_text(phone, "לא התקבלו ערכים תקינים. נסה שוב, מופרד בפסיקים.")
            return
        db.set_setting(state["setting_key"], new_values)
        db.clear_state(phone)
        confirm_and_menu(phone, f'✅ הרשימה עודכנה: {", ".join(new_values)}')
        return

    # מצב לא מוכר - נאפס ונחזיר לתפריט
    db.clear_state(phone)
    send_main_menu(phone)


# ---------- עזרים ----------

def confirm_and_menu(phone, confirmation_text):
    now = datetime.now(TZ).strftime("%H:%M")
    wa.send_text(phone, f"{confirmation_text} בשעה {now}")
    send_main_menu(phone)


def build_summary(period):
    now = datetime.now(TZ)
    if period == "daily":
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        title = "סיכום יומי"
    elif period == "weekly":
        start = now - timedelta(days=7)
        title = "סיכום שבועי (7 ימים אחרונים)"
    else:
        start = now - timedelta(days=30)
        title = "סיכום חודשי (30 ימים אחרונים)"

    entries = db.get_entries(start=start.isoformat())

    counts = {}
    milk_total_ml = 0
    for e in entries:
        counts[e["category"]] = counts.get(e["category"], 0) + 1
        if e["category"] in ("ate_milk",):
            milk_total_ml += e["details"].get("ml", 0)

    lines = [f"📊 {title}", ""]
    for cat, label in CATEGORY_LABELS.items():
        if cat in counts:
            lines.append(f"{label}: {counts[cat]}")
    if milk_total_ml:
        lines.append(f'סה"כ חלב שנאכל: {milk_total_ml} מ"ל')

    if len(lines) == 2:
        lines.append("אין דיווחים בתקופה הזו.")

    return "\n".join(lines)


def export_excel(phone):
    entries = db.get_entries()
    with tempfile.TemporaryDirectory() as tmp_dir:
        filename = f"מעקב_תינוק_{datetime.now(TZ).strftime('%Y%m%d_%H%M')}.xlsx"
        path = os.path.join(tmp_dir, filename)
        build_excel(entries, path)

        media_id = wa.upload_media(
            path, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        if media_id:
            wa.send_document(phone, media_id, filename, caption="הנה כל הנתונים 📁")
        else:
            wa.send_text(phone, "משהו השתבש בשליחת הקובץ. נסה שוב מאוחר יותר.")

    send_main_menu(phone)
