import requests
import time
import uuid
import re
import random
import logging
import threading

# ================== إعداد السجلات ==================
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] [%(threadName)s] %(message)s',
    datefmt='%H:%M:%S'
)
logger = logging.getLogger(__name__)

# ================== بيانات الحسابين ==================
ACCOUNTS = [
    {
        "name": "Samsung A15",
        "email": "miricanmoroco@gmail.com",
        "password": "AjwX@3SVMctzTqj",
        "headers": {
            "User-Agent": "Mozilla/5.0 (Linux; Android 14; SM-A155F) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Mobile Safari/537.36",
            "sec-ch-ua": '"Chromium";v="122", "Not(A:Brand";v="24", "Google Chrome";v="122"',
            "sec-ch-ua-mobile": "?1",
            "sec-ch-ua-platform": '"Android"',
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "ar,en-US;q=0.9,en;q=0.8",
            "Origin": "https://buxu.me",
            "Referer": "https://buxu.me/login"
        }
    },
    {
        "name": "iPhone",
        "email": "xcataloni78@gmail.com",
        "password": "HAMZA-BOUTAHER78",
        "headers": {
            "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Mobile/15E148 Safari/604.1",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "ar,en-US;q=0.9,en;q=0.8",
            "Origin": "https://buxu.me",
            "Referer": "https://buxu.me/login"
        }
    }
]

URLS = {
    "login": "https://buxu.me/api/auth/login",
    "faucet": "https://buxu.me/api/faucet",
    "home": "https://buxu.me/home",
    "ping": "https://buxu.me/api/messages?summary=1"
}

# ================== محرك التشغيل المستقل لكل حساب ==================
def run_account_bot(account):
    acc_name = account["name"]
    session = requests.Session()
    session.headers.update(account["headers"])
    
    # 1. تسجيل الدخول
    logger.info(f"⏳ [{acc_name}] جاري الاتصال...")
    try:
        res = session.post(URLS["login"], json={"email": account["email"], "password": account["password"]}, timeout=15)
        if res.status_code not in [200, 201, 204]:
            logger.error(f"❌ [{acc_name}] فشل الدخول ({res.status_code}): {res.text}")
            return
    except Exception as e:
        logger.error(f"❌ [{acc_name}] خطأ في الشبكة: {e}")
        return

    # جلب الاسم
    try:
        h = {"Accept": "text/html,application/xhtml+xml", "Referer": URLS["home"], "Sec-Fetch-Mode": "navigate"}
        home_res = session.get(URLS["home"], headers=h, timeout=15)
        name_m = re.search(r'title="([^"]+)" class="truncate text-slate-700"', home_res.text)
        user = name_m.group(1) if name_m else "غير معروف"
        logger.info(f"✅ [{acc_name}] تم الدخول بنجاح: {user}")
    except:
        logger.info(f"✅ [{acc_name}] تم الدخول (تعذر جلب الاسم)")

    # 2. حلقة التسلق المستقلة
    while True:
        try:
            time.sleep(random.uniform(1.0, 3.0)) # تأخير عشوائي
            
            session.headers.update({"Referer": "https://buxu.me/faucet", "Accept": "application/json"})
            payload = {"action": "START", "requestId": str(uuid.uuid4()), "token": ""}
            res = session.post(URLS["faucet"], json=payload, timeout=15)
            data = res.json()

            if res.status_code in [200, 201]:
                amt = data.get("round", {}).get("amount", 0) / 1000000.0
                streak = data.get("gate", {}).get("streak", 0)
                logger.info(f"💰 [{acc_name}] مبروك! ربحت: {amt:.6f} ₽ | سلسلة: {streak}")
                wait_time = 305
                
            elif res.status_code == 429 and "gate" in data:
                wait_time = int((data["gate"]["readyAt"] - int(time.time()*1000))/1000) + random.randint(2, 4)
                logger.info(f"⏳ [{acc_name}] يجب الانتظار: {wait_time//60} دقيقة و {wait_time%60} ثانية")
                
            # 🚨 التعديل الجديد: التعامل مع إشارة الكابتشا الوهمية
            elif data.get("gate", {}).get("captchaRequired"):
                logger.warning(f"⚠️ [{acc_name}] السيرفر أرسل إشارة حظر (كابتشا). انتظار 30 ثانية وإعادة المحاولة...")
                time.sleep(30)
                continue # إعادة المحاولة بدون الخروج من الحلقة
                
            else:
                logger.warning(f"⚠️ [{acc_name}] رد غير متوقع: {data}")
                wait_time = 30

            # --- الانتظار المستقل مع الحفاظ على الجلسة ---
            elapsed = 0
            while elapsed < wait_time:
                time.sleep(1)
                elapsed += 1
                
                # كل 60 ثانية: إرسال Keep-Alive وطباعة حالة الانتظار
                if elapsed % 60 == 0 or elapsed == wait_time:
                    try: session.get(URLS["ping"], timeout=5)
                    except: pass
                    
                    rem = wait_time - elapsed
                    if rem > 0:
                        logger.info(f"💤 [{acc_name}] متبقي: {rem//60} دقيقة و {rem%60} ثانية (الجلسة نشطة)")

        except requests.exceptions.RequestException:
            logger.error(f"❌ [{acc_name}] انقطاع في الشبكة. إعادة المحاولة بعد 15 ثانية...")
            time.sleep(15)
        except Exception as e:
            logger.error(f"❌ [{acc_name}] خطأ مفاجئ: {e}")
            time.sleep(10)

# ================== تشغيل الحسابين معاً ==================
if __name__ == "__main__":
    print("="*60)
    print("🚀 نظام التسلق المتعدد (Multi-Account Smart Bot) 🚀".center(60))
    print("="*60)
    
    threads = []
    for acc in ACCOUNTS:
        # إنشاء خيط منفصل لكل حساب
        t = threading.Thread(target=run_account_bot, args=(acc,), name=acc["name"])
        t.daemon = True 
        threads.append(t)
        t.start()
    
    try:
        for t in threads:
            t.join()
    except KeyboardInterrupt:
        print("\n🛑 تم إيقاف جميع الحسابات يدوياً.")