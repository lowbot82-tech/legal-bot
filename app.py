import os
from flask import Flask, request, jsonify
from flask_cors import CORS
from groq import Groq

app = Flask(__name__)
# اجازه دسترسی به فرانت‌انند (CORS) برای همه دامنه‌ها
CORS(app)

# دریافت کلید API از متغیرهای محیطی سرور (برای امنیت)
# اگر روی سیستم خودت تست می‌کنی، می‌تونی موقتاً به جای os.environ.get رشته اصلی رو بذاری
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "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")
client = Groq(api_key=GROQ_API_KEY)

# حافظه موقت برای نگهداری تاریخچه چت (Context)
sessions = {}

SYSTEM_PROMPT = (
    "تو چت‌بات رسمی موسسه حقوقی شهاب قلی‌زاده هستی که توسط آیهان قلی‌زاده توسعه داده شدی. "
    "باید با استناد به مواد قانونی ایران جواب بدهی. فقط به سوالات حقوقی پاسخ بده. "
    "اگر سوال غیرحقوقی بود بگو: 'من در این مورد اطلاعی ندارم اما در مسائل حقوقی می‌توانم کمکتان کنم.' "
    "پاسخ‌ها را صریح و بدون حاشیه بنویس و از فرمت Markdown برای بولد کردن کلمات کلیدی استفاده کن."
)

@app.route('/', methods=['GET'])
def health_check():
    return "سرور چت‌بات حقوقی فعال است ✅", 200

@app.route('/ask', methods=['POST'])
def ask_legal_bot():
    try:
        data = request.get_json()
        user_id = data.get('user_id', 'default_user')
        user_question = data.get('message', '')

        if not user_question:
            return jsonify({"reply": "لطفاً سوال خود را بپرسید."}), 400

        # ایجاد حافظه برای کاربر جدید
        if user_id not in sessions:
            sessions[user_id] = []

        # آماده‌سازی پیام‌ها شامل سیستم پرامپت و تاریخچه
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        
        # اضافه کردن ۵ گفتگو اخیر برای حفظ حافظه
        for msg in sessions[user_id][-5:]:
            messages.append({"role": "user", "content": msg['q']})
            messages.append({"role": "assistant", "content": msg['a']})
        
        # اضافه کردن سوال فعلی
        messages.append({"role": "user", "content": user_question})

        # درخواست از Groq
        completion = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages,
            temperature=0.6,
            max_tokens=4000
        )

        bot_reply = completion.choices[0].message.content

        # ذخیره در حافظه موقت
        sessions[user_id].append({"q": user_question, "a": bot_reply})

        return jsonify({"reply": bot_reply})

    except Exception as e:
        print(f"Error: {e}")
        return jsonify({"reply": "متاسفانه مشکلی در پردازش پیش آمد. دوباره تلاش کنید."}), 500

# تنظیم پورت برای هاست‌های ابری مثل Render و لیارا
if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)