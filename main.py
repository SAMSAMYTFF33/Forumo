import requests
import time
import json
import random
import uuid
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
            "User-Agent": "Mozilla/5.0 (Linux; Android 14; SM-A546B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Mobile Safari/537.36",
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
    "tasks": "https://buxu.me/api/tasks/available?search=&durations=",
    "active": "https://buxu.me/api/tasks/active-visits",
    "ping": "https://buxu.me/api/messages?summary=1"
}

# ================== دالة تسجيل الدخول ==================
def do_login(session, account):
    try:
        res = session.post(URLS["login"], json={"email": account["email"], "password": account["password"]}, timeout=15)
        return res.status_code in [200, 201, 204]
    except:
        return False

# ================== 1. محرك الرافعة (Faucet) ==================
def faucet_worker(account):
    acc_name = account["name"]
    session = requests.Session()
    session.headers.update(account["headers"])
    
    if not do_login(session, account):
        logger.error(f"❌ [{acc_name}] فشل تسجيل الدخول في الرافعة.")
        return
        
    logger.info(f"✅ [{acc_name}] تم تفعيل بوت الرافعة.")

    while True:
        try:
            time.sleep(random.uniform(1.0, 3.0))
            session.headers.update({"Referer": "https://buxu.me/faucet"})
            
            payload = {"action": "START", "requestId": str(uuid.uuid4()), "token": ""}
            res = session.post(URLS["faucet"], json=payload, timeout=15)
            data = res.json()

            if res.status_code in [200, 201]:
                amt = data.get("round", {}).get("amount", 0) / 1000000.0
                streak = data.get("gate", {}).get("streak", 0)
                logger.info(f"💰 [{acc_name}] (الرافعة) ربحت: {amt:.6f} ₽ | سلسلة: {streak}")
                wait_time = 305 # 5 دقائق + 5 ثواني أمان
            elif res.status_code == 429 and "gate" in data:
                wait_time = int((data["gate"]["readyAt"] - int(time.time()*1000))/1000) + random.randint(2, 4)
                logger.info(f"⏳ [{acc_name}] (الرافعة) يجب الانتظار: {wait_time//60} دقيقة و {wait_time%60} ثانية")
            elif data.get("gate", {}).get("captchaRequired"):
                logger.warning(f"⚠️ [{acc_name}] (الرافعة) حظر مؤقت. انتظار 30 ثانية...")
                time.sleep(30)
                continue
            else:
                wait_time = 30

            # الانتظار مع الحفاظ على الجلسة (Keep-Alive)
            elapsed = 0
            while elapsed < wait_time:
                time.sleep(1)
                elapsed += 1
                if elapsed % 60 == 0:
                    try: session.get(URLS["ping"], timeout=5)
                    except: pass
        except Exception as e:
            logger.error(f"❌ [{acc_name}] خطأ في الرافعة: {e}")
            time.sleep(10)

# ================== 2. محرك المهام (Tasks) ==================
def tasks_worker(account):
    acc_name = account["name"]
    session = requests.Session()
    session.headers.update(account["headers"])
    
    if not do_login(session, account):
        logger.error(f"❌ [{acc_name}] فشل تسجيل الدخول في المهام.")
        return
        
    logger.info(f"✅ [{acc_name}] تم تفعيل بوت المهام (يعمل كل 30 دقيقة).")

    while True:
        try:
            session.headers.update({"Referer": "https://buxu.me/tasks"})
            logger.info(f"🔍 [{acc_name}] (المهام) جاري فحص المهام المتاحة...")

            # 1. تنظيف المهام المعلقة (إن وجدت من تشغيل سابق)
            active_res = session.get(URLS["active"], timeout=15)
            if active_res.status_code == 200:
                visits = active_res.json().get("visits", [])
                for v in visits:
                    t_id = v.get("taskId")
                    v_id = v.get("visitId")
                    duration = v.get("durationSeconds", 30)
                    logger.info(f"🔧 [{acc_name}] (المهام) وجد مهمة معلقة. جاري استكمالها...")
                    
                    # تشغيل المؤقت
                    session.post(f"https://buxu.me/api/tasks/{t_id}/timer", json={"visitId": v_id, "action": "RESUME"}, timeout=15)
                    
                    # الانتظار المطلوب
                    time.sleep(duration + 3)
                    
                    # محاولة الإنهاء (مع إعادة المحاولة إذا لزم الأمر)
                    for _ in range(3):
                        fin = session.post(f"https://buxu.me/api/tasks/{t_id}/complete", json={}, timeout=15)
                        if fin.status_code == 200: break
                        time.sleep(5)
                    logger.info(f"✅ [{acc_name}] (المهام) تم تحرير الحساب من المهمة المعلقة.")

            # 2. جلب وتنفيذ المهام الجديدة
            res = session.get(URLS["tasks"], timeout=15)
            if res.status_code == 200:
                tasks = res.json().get("tasks", [])
                if tasks:
                    logger.info(f"✨ [{acc_name}] (المهام) وجد {len(tasks)} مهمة. جاري التنفيذ...")
                    for task in tasks:
                        t_id = task.get("id")
                        title = task.get("title", "")[:30]
                        duration = task.get("durationSeconds", 30)
                        
                        # أ. طلب البدء
                        start_res = session.post(f"https://buxu.me/api/tasks/{t_id}/start", json={}, timeout=15)
                        if start_res.status_code not in [200, 201]: 
                            logger.warning(f"⚠️ [{acc_name}] (المهام) فشل بدء المهمة: {title}")
                            continue
                        
                        # ب. تشغيل المؤقت
                        v_id = start_res.json().get("visitId")
                        session.post(f"https://buxu.me/api/tasks/{t_id}/timer", json={"visitId": v_id, "action": "RESUME"}, timeout=15)
                        
                        # ج. الانتظار الطبيعي (بدون أي خداع)
                        logger.info(f"⏳ [{acc_name}] (المهام) انتظار {duration} ثانية للمهمة: {title}")
                        time.sleep(duration + random.uniform(2.0, 4.0))
                        
                        # د. طلب الإنهاء
                        earned_logged = False
                        for attempt in range(3):
                            fin = session.post(f"https://buxu.me/api/tasks/{t_id}/complete", json={}, timeout=15)
                            if fin.status_code == 200:
                                earned = float(fin.json().get("earnedMilliRub", 0)) / 1000
                                logger.info(f"💰 [{acc_name}] (المهام) مبروك! ربحت: {earned:.4f} ₽ من مهمة {title}")
                                earned_logged = True
                                break
                            else:
                                time.sleep(5)
                        
                        if not earned_logged:
                            logger.warning(f"⚠️ [{acc_name}] (المهام) تعذر إنهاء المهمة: {title}")
                            
                else:
                    logger.info(f"💤 [{acc_name}] (المهام) لا توجد مهام جديدة حالياً.")
            
            # 3. النوم لمدة 30 دقيقة قبل الفحص القادم
            logger.info(f"💤 [{acc_name}] (المهام) سأستريح 30 دقيقة قبل الفحص القادم...")
            time.sleep(1800) 

        except Exception as e:
            logger.error(f"❌ [{acc_name}] خطأ في المهام: {e}")
            time.sleep(60)

# ================== التشغيل الرئيسي (Threading) ==================
if __name__ == "__main__":
    print("="*60)
    print("🚀 النظام الشامل الآمن (الرافعة + المهام) 🚀".center(60))
    print("="*60)
    
    threads = []
    for acc in ACCOUNTS:
        # خيط مستقل للرافعة
        t_faucet = threading.Thread(target=faucet_worker, args=(acc,), name=f"{acc['name']}-Faucet")
        t_faucet.daemon = True
        threads.append(t_faucet)
        
        # خيط مستقل للمهام
        t_tasks = threading.Thread(target=tasks_worker, args=(acc,), name=f"{acc['name']}-Tasks")
        t_tasks.daemon = True
        threads.append(t_tasks)

    # بدء جميع الخيوط معاً
    for t in threads:
        t.start()
        time.sleep(1) # تأخير بسيط بين بدء كل خيط

    try:
        for t in threads:
            t.join()
    except KeyboardInterrupt:
        print("\n🛑 تم إيقاف النظام يدوياً.")