# בוט וואטסאפ למעקב אחר תינוק 👶

בוט המשתמש ב-**Meta WhatsApp Cloud API** לניהול מעקב יומי אחר התינוק: פיפי, קקי, חלב, כדורים וויטמינים - עם תפריט כפתורים, סיכומים תקופתיים וייצוא לאקסל.

---

## שלב 1: הקמת אפליקציית WhatsApp ב-Meta (חד פעמי)

1. היכנס ל-[Meta for Developers](https://developers.facebook.com/) והתחבר עם חשבון פייסבוק.
2. **My Apps → Create App → סוג "Business"**. תן שם לאפליקציה.
3. בתוך האפליקציה, הוסף את המוצר **WhatsApp**.
4. במסך **WhatsApp → API Setup** תמצא:
   - **Temporary access token** (בתוקף 24 שעות - לבדיקות בלבד).
   - **Phone number ID** - זה מה שצריך להכניס ל-`PHONE_NUMBER_ID`.
   - מספר טסט חינמי שאפשר לשלוח אליו הודעות (עד 5 נמענים מאושרים - בדיוק מספיק לך ולאשתך).
5. באותו מסך, תחת "To", הוסף את מספר הטלפון שלך ושל אשתך ואמת אותם (יישלח קוד ב-WhatsApp).

### הפיכת הטוקן לקבוע (מומלץ, כדי שלא תצטרך לחדש כל 24 שעות)
1. עבור ל-**Business Settings → Users → System Users**.
2. צור System User חדש, תן לו הרשאת גישה לאפליקציה עם `whatsapp_business_messaging`.
3. צור טוקן קבוע (Permanent Token) עבורו - זה מה שיכנס ל-`WHATSAPP_TOKEN`.

---

## שלב 2: הרצה מקומית (לבדיקה לפני פריסה)

```bash
cd baby_bot
python -m venv venv
source venv/bin/activate  # ב-Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# ערוך את .env ומלא את הערכים
```

הרצה:
```bash
python app.py
```

כדי ש-Meta יוכל להגיע לשרת המקומי שלך לבדיקה, אפשר להשתמש ב-[ngrok](https://ngrok.com/):
```bash
ngrok http 5000
```
זה ייתן לך כתובת ציבורית זמנית (למשל `https://abcd1234.ngrok-free.app`).

---

## שלב 3: פריסה ל-Railway (מומלץ - חינמי בהתחלה)

1. העלה את התיקייה הזו ל-repository ב-GitHub.
2. היכנס ל-[Railway](https://railway.app/) → **New Project → Deploy from GitHub repo**.
3. בחר את הריפו. Railway יזהה אוטומטית את `requirements.txt` ואת ה-`Procfile`.
4. תחת **Variables**, הוסף את כל המשתנים מתוך `.env.example` עם הערכים האמיתיים שלך.
5. **חשוב - שמירת הנתונים:** ברירת המחדל של Railway מוחקת קבצים בכל דיפלוי מחדש. כדי לשמור את מסד הנתונים (SQLite) לצמיתות:
   - בפרויקט ב-Railway, לך ל-**Settings → Volumes → New Volume**.
   - Mount Path: `/data`
   - עדכן את משתנה הסביבה: `DATABASE_PATH=/data/baby_bot.db`
6. אחרי הדיפלוי הראשון, Railway ייתן לך דומיין ציבורי, למשל:
   `https://baby-bot-production.up.railway.app`

---

## שלב 4: חיבור ה-Webhook ב-Meta

1. חזור ל-**WhatsApp → Configuration** באפליקציה שיצרת ב-Meta.
2. **Edit** בשדה Webhook:
   - **Callback URL:** `https://<הדומיין-שלך>/webhook`
   - **Verify Token:** בדיוק אותו ערך שהגדרת ב-`VERIFY_TOKEN`
3. לחץ **Verify and Save**.
4. תחת **Webhook fields**, הירשם (Subscribe) לשדה **messages**.

עכשיו כל הודעה שתישלח למספר הטסט תגיע לשרת שלך!

---

## שלב 5: שימוש בבוט

שלח כל הודעה (למשל "היי") למספר הטסט של הוואטסאפ - תקבל תפריט עם רשימת אפשרויות:

- 💦 פיפי / 💩 קקי - נרשם מיידית עם השעה.
- 🍼 חלב למקרר - בוחרים בקבוק (A/B/C) ואז שולחים כמות במ"ל.
- 🥛 אכל חלב - בוחרים מקור (בקבוק/הקפאה), ואם בקבוק - גם איזה, ואז כמות.
- 💊 לקחתי כדור - נורופן/אקמול.
- 🧴 ויטמינים - לאמא/לתינוק.
- 🧊 חלב להקפאה - כמות במ"ל.
- 📊 סיכום - יומי/שבועי/חודשי.
- 📥 ייצוא לאקסל - שולח קובץ xlsx עם כל ההיסטוריה.
- ✏️ עריכה - שינוי שמות בקבוקים / סוגי כדורים / יעדי ויטמינים.

---

## הערות אבטחה

- הבוט מוגבל למספרים שהוגדרו ב-`ALLOWED_NUMBERS` בלבד - כל הודעה ממספר אחר מתעלמת.
- כל עוד האפליקציה ב-Meta במצב **Development**, רק מספרים שאישרת ידנית (עד 5) יכולים לשלוח הודעות. זה בדיוק מתאים לשימוש אישי כמו שלכם - אין צורך ב-App Review של Meta.

---

## מבנה הפרויקט

```
baby_bot/
├── app.py              # שרת Flask + webhook
├── handlers.py         # לוגיקת הבוט והתפריטים
├── whatsapp.py         # שליחת הודעות ל-WhatsApp Cloud API
├── database.py         # שכבת SQLite (דיווחים, הגדרות, מצב שיחה)
├── excel_export.py     # בניית קובץ אקסל
├── requirements.txt
├── Procfile
└── .env.example
```

## הרחבות אפשריות בעתיד

- הוספת גרפים לסיכומים (למשל שעות שינה/פיפי לאורך היום).
- תזכורות אוטומטיות (למשל "לא דווח פיפי כבר 4 שעות").
- תמיכה ביותר מ-3 בקבוקים (יידרש מעבר להודעת רשימה במקום כפתורים בשלב הבקבוק).
