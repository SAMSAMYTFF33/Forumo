import requests
import time
import json
import uuid
import logging
import threading

logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] [%(threadName)s] %(message)s',
    datefmt='%H:%M:%S'
)
logger = logging.getLogger(__name__)

# ================== مولّد البصمات ==================
def android_headers(device_model, android_version="14"):
    return {
        "User-Agent": f"Mozilla/5.0 (Linux; Android {android_version}; {device_model}) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Mobile Safari/537.36",
        "sec-ch-ua": '"Chromium";v="122", "Not(A:Brand";v="24", "Google Chrome";v="122"',
        "sec-ch-ua-mobile": "?1",
        "sec-ch-ua-platform": '"Android"',
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "ar,en-US;q=0.9,en;q=0.8",
        "Origin": "https://buxu.me",
        "Referer": "https://buxu.me/login"
    }

def ios_headers():
    return {
        "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Mobile/15E148 Safari/604.1",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "ar,en-US;q=0.9,en;q=0.8",
        "Origin": "https://buxu.me",
        "Referer": "https://buxu.me/login"
    }

# ================== 9 حسابات ببصمات فريدة ==================
ACCOUNTS = [
    {"name": "Samsung-A54",   "email": "miricanmoroco@gmail.com", "password": "AjwX@3SVMctzTqj", "headers": android_headers("SM-A546B", "14")},
    {"name": "iPhone-14Pro",  "email": "xcataloni78@gmail.com",   "password": "HAMZA-BOUTAHER78", "headers": ios_headers()},
    {"name": "Samsung-S23U",  "email": "france260026@gmail.com",  "password": "france260026",     "headers": android_headers("SM-S918B", "14")},
    {"name": "iPhone-15Pro",  "email": "lolaoliver344@gmail.com", "password": "lolaoliver344",    "headers": ios_headers()},
    {"name": "Redmi-Note13",  "email": "samsamytff@gmail.com",    "password": "samsamytff",       "headers": android_headers("2312DRA50G", "13")},
    {"name": "Pixel-8",       "email": "ivanoliver9945@gmail.com","password": "ivano99",          "headers": android_headers("Pixel 8", "14")},
    {"name": "iPhone-13",     "email": "azaa29114@gmail.com",     "password": "azaa29114",        "headers": ios_headers()},
    {"name": "Huawei-P30Pro", "email": "bizo36861@gmail.com",     "password": "bizo36861",        "headers": android_headers("VOG-L29", "10")},
    {"name": "OnePlus-11",    "email": "monasamytrr@gmail.com",   "password": "monasamytrr",      "headers": android_headers("CPH2449", "14")},
]

URLS = {
    "login":  "https://buxu.me/api/auth/login",
    "faucet": "https://buxu.me/api/faucet",
    "tasks":  "https://buxu.me/api/tasks/available?search=&durations=",
    "active": "https://buxu.me/api/tasks/active-visits",
    "ping":   "https://buxu.me/api/messages?summary=1"
}

# ================== الإعدادات الزمنية الدقيقة ==================
FAUCET_CYCLE = 303    # دورة الرافعة بالثواني (300 + 3 أمان)
TASKS_CYCLE = 1800    # دورة المهام بالثواني (30 دقيقة)

# ================== دوال مساعدة ==================
def do_login(session, account, retries=3):
    for attempt in range(retries):
        try:
            res = session.post(URLS["login"], json={"email": account["email"], "password": account["password"]}, timeout=15)
            if res.status_code in [200, 201, 204]:
                return True
            logger.warning(f"⚠️ [{account['name']}] فشل الدخول ({res.status_code}) - محاولة {attempt+1}/{retries}")
            time.sleep(5)
        except Exception as e:
            logger.warning(f"⚠️ [{account['name']}] خطأ اتصال - محاولة {attempt+1}/{retries}: {e}")
            time.sleep(5)
    return False

def sleep_until(target_time, session, ping_url):
    """نوم دقيق حتى الوقت المحدد مع إرسال Keep-Alive كل 60 ثانية"""
    while True:
        remaining = target_time - time.time()
        if remaining <= 0:
            return
        if remaining > 65:
            time.sleep(60)
            try:
                session.get(ping_url, timeout=5)
            except:
                pass
        else:
            time.sleep(remaining + 0.2)
            return

# ================== 1. الرافعة ==================
def faucet_worker(account, initial_delay):
    acc_name = account["name"]
    if initial_delay > 0:
        logger.info(f"🕐 [{acc_name}] سيبدأ الرافعة بعد {initial_delay:.1f}ث")
    time.sleep(initial_delay)
    
    session = requests.Session()
    session.headers.update(account["headers"])
    
    if not do_login(session, account):
        logger.error(f"❌ [{acc_name}] فشل الدخول - الرافعة")
        return
    
    logger.info(f"✅ [{acc_name}] الرافعة مفعلة")
    
    while True:
        try:
            session.headers.update({"Referer": "https://buxu.me/faucet"})
            payload = {"action": "START", "requestId": str(uuid.uuid4()), "token": ""}
            req_time = time.time()
            res = session.post(URLS["faucet"], json=payload, timeout=15)
            data = res.json()
            
            if res.status_code in [200, 201]:
                amt = data.get("round", {}).get("amount", 0) / 1000000.0
                streak = data.get("gate", {}).get("streak", 0)
                logger.info(f"💰 [{acc_name}] ربحت: {amt:.6f} ₽ | سلسلة: {streak}")
            elif res.status_code == 429 and "gate" in data:
                logger.info(f"⏳ [{acc_name}] في فترة الانتظار")
            elif data.get("gate", {}).get("captchaRequired"):
                logger.warning(f"⚠️ [{acc_name}] حظر مؤقت. انتظار 45ث...")
                time.sleep(45)
                continue
            else:
                logger.warning(f"⚠️ [{acc_name}] رد غير متوقع ({res.status_code})")
                time.sleep(30)
                continue
            
            # ✅ التوقيت الدقيق: readyAt من السيرفر + 3 ثواني أمان = دورة 303ث
            if "gate" in data and "readyAt" in data["gate"]:
                next_ready = (data["gate"]["readyAt"] / 1000.0) + 3.0
            else:
                next_ready = req_time + FAUCET_CYCLE
            
            wait_s = next_ready - time.time()
            logger.info(f"💤 [{acc_name}] المحاولة القادمة بعد {wait_s:.0f}ث")
            
            sleep_until(next_ready, session, URLS["ping"])
            
        except Exception as e:
            logger.error(f"❌ [{acc_name}] خطأ: {e}")
            time.sleep(15)

# ================== 2. المهام ==================
def tasks_worker(account, initial_delay):
    acc_name = account["name"]
    if initial_delay > 0:
        logger.info(f"🕐 [{acc_name}] ستبدأ المهام بعد {initial_delay:.0f}ث")
    time.sleep(initial_delay)
    
    session = requests.Session()
    session.headers.update(account["headers"])
    
    if not do_login(session, account):
        logger.error(f"❌ [{acc_name}] فشل الدخول - المهام")
        return
    
    logger.info(f"✅ [{acc_name}] المهام مفعلة")
    
    # للحفاظ على المرحلة (Phase)
    next_cycle_time = time.time()
    
    while True:
        try:
            session.headers.update({"Referer": "https://buxu.me/tasks"})
            logger.info(f"🔍 [{acc_name}] فحص المهام...")
            
            # تنظيف المهام المعلقة
            active_res = session.get(URLS["active"], timeout=15)
            if active_res.status_code == 200:
                visits = active_res.json().get("visits", [])
                for v in visits:
                    t_id = v.get("taskId")
                    v_id = v.get("visitId")
                    duration = v.get("durationSeconds", 30)
                    logger.info(f"🔧 [{acc_name}] مهمة معلقة، جاري استكمالها...")
                    session.post(f"https://buxu.me/api/tasks/{t_id}/timer", json={"visitId": v_id, "action": "RESUME"}, timeout=15)
                    time.sleep(duration + 3)
                    for _ in range(3):
                        fin = session.post(f"https://buxu.me/api/tasks/{t_id}/complete", json={}, timeout=15)
                        if fin.status_code == 200: break
                        time.sleep(5)
                    logger.info(f"✅ [{acc_name}] تم تحرير مهمة معلقة.")
            
            # المهام الجديدة
            res = session.get(URLS["tasks"], timeout=15)
            if res.status_code == 200:
                tasks = res.json().get("tasks", [])
                if tasks:
                    logger.info(f"✨ [{acc_name}] {len(tasks)} مهمة")
                    for task in tasks:
                        t_id = task.get("id")
                        title = task.get("title", "")[:30]
                        duration = task.get("durationSeconds", 30)
                        
                        start_res = session.post(f"https://buxu.me/api/tasks/{t_id}/start", json={}, timeout=15)
                        if start_res.status_code not in [200, 201]:
                            continue
                        
                        v_id = start_res.json().get("visitId")
                        session.post(f"https://buxu.me/api/tasks/{t_id}/timer", json={"visitId": v_id, "action": "RESUME"}, timeout=15)
                        
                        logger.info(f"⏳ [{acc_name}] انتظار {duration}ث: {title}")
                        time.sleep(duration + 3)
                        
                        for _ in range(3):
                            fin = session.post(f"https://buxu.me/api/tasks/{t_id}/complete", json={}, timeout=15)
                            if fin.status_code == 200:
                                earned = float(fin.json().get("earnedMilliRub", 0)) / 1000
                                logger.info(f"💰 [{acc_name}] ربحت: {earned:.4f} ₽")
                                break
                            time.sleep(5)
                else:
                    logger.info(f"💤 [{acc_name}] لا مهام")
            
        except Exception as e:
            logger.error(f"❌ [{acc_name}] خطأ: {e}")
        
        # الحفاظ على المرحلة: نضيف الدورة للوقت السابق (وليس للوقت الحالي)
        next_cycle_time += TASKS_CYCLE
        if next_cycle_time < time.time():
            next_cycle_time = time.time() + TASKS_CYCLE
        
        wait_s = next_cycle_time - time.time()
        logger.info(f"💤 [{acc_name}] المهام القادمة بعد {wait_s:.0f}ث")
        sleep_until(next_cycle_time, session, URLS["ping"])

# ================== التشغيل الرئيسي ==================
if __name__ == "__main__":
    n = len(ACCOUNTS)
    faucet_stagger = FAUCET_CYCLE / n    # 303 / 9 = 33.67ث
    tasks_stagger  = TASKS_CYCLE / n     # 1800 / 9 = 200ث
    
    print("="*65)
    print(f"🚀 نظام {n} حسابات - رافعة + مهام (جدولة دقيقة)".center(65))
    print("="*65)
    print(f"⏱️  الرافعة: دورة {FAUCET_CYCLE}ث - تأخير أولي {faucet_stagger:.1f}ث بين الحسابات")
    print(f"⏱️  المهام:  دورة {TASKS_CYCLE//60}د - تأخير أولي {tasks_stagger:.0f}ث بين الحسابات")
    print("="*65)
    
    threads = []
    for i, acc in enumerate(ACCOUNTS):
        # خيط الرافعة
        t_f = threading.Thread(
            target=faucet_worker,
            args=(acc, i * faucet_stagger),
            name=f"{acc['name']}-Faucet"
        )
        t_f.daemon = True
        threads.append(t_f)
        
        # خيط المهام
        t_t = threading.Thread(
            target=tasks_worker,
            args=(acc, i * tasks_stagger),
            name=f"{acc['name']}-Tasks"
        )
        t_t.daemon = True
        threads.append(t_t)
    
    for t in threads:
        t.start()
        time.sleep(0.1)
    
    print(f"\n✅ تم تشغيل {len(threads)} خيط\n")
    
    try:
        for t in threads:
            t.join()
    except KeyboardInterrupt:
        print("\n🛑 إيقاف يدوي")