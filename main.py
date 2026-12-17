import requests
import time
import uuid
import logging
import threading
import random

logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] [%(threadName)s] %(message)s',
    datefmt='%H:%M:%S'
)
logger = logging.getLogger(__name__)

# ================== البصمات ==================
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

# ================== توزيع البروكسي ==================
PROXY_CONFIGS = {
    "xcataloni78@gmail.com":    {"ip": "45.38.107.97:6014",   "user": "lmgeodgo", "pass": "9zcdb45r3q6v", "sub": "lmgeodgo"},
    "france260026@gmail.com":   {"ip": "198.23.243.226:6361", "user": "lmgeodgo", "pass": "9zcdb45r3q6v", "sub": "lmgeodgo"},
    "lolaoliver344@gmail.com":  {"ip": "38.154.185.97:6370",  "user": "lmgeodgo", "pass": "9zcdb45r3q6v", "sub": "lmgeodgo"},
    "samsamytff@gmail.com":     {"ip": "198.46.161.42:5092",  "user": "xhyajcsm", "pass": "ma7sxvrvrtrp", "sub": "xhyajcsm"},
    "ivanoliver9945@gmail.com": {"ip": "64.137.10.153:5803",  "user": "xhyajcsm", "pass": "ma7sxvrvrtrp", "sub": "xhyajcsm"},
    "azaa29114@gmail.com":      {"ip": "104.164.49.38:7693",  "user": "xhyajcsm", "pass": "ma7sxvrvrtrp", "sub": "xhyajcsm"},
    "bizo36861@gmail.com":      {"ip": "23.26.71.145:5628",   "user": "kqdwgasw", "pass": "lqcuskfjlt0g", "sub": "kqdwgasw"},
    "monasamytrr@gmail.com":    {"ip": "104.239.107.47:5699", "user": "kqdwgasw", "pass": "lqcuskfjlt0g", "sub": "kqdwgasw"},
}
# miricanmoroco@gmail.com → بدون بروكسي (IP محلي)

# ================== الحسابات ==================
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
    "ping":   "https://buxu.me/api/messages?summary=1",
    "ipify":  "https://api.ipify.org?format=json"
}

FAUCET_CYCLE = 303
CAPTCHA_WAIT = 60
TASKS_CYCLE  = 1800

# ================== دوال البروكسي ==================
def setup_proxy(session, account):
    """إعداد البروكسي للجلسة"""
    cfg = PROXY_CONFIGS.get(account["email"])
    if cfg is None:
        logger.info(f"🔓 [{account['name']}] بدون بروكسي (IP محلي)")
        return None
    proxy_url = f"http://{cfg['user']}:{cfg['pass']}@{cfg['ip']}"
    session.proxies = {"http": proxy_url, "https": proxy_url}
    logger.info(f"🌐 [{account['name']}] بروكسي: {cfg['ip']} | {cfg['sub']}")
    return cfg

def test_proxy_ip(session, account):
    """التحقق من عمل البروكسي"""
    try:
        res = session.get(URLS["ipify"], timeout=10)
        ip = res.json().get("ip", "?")
        logger.info(f"✅ [{account['name']}] IP الظاهر: {ip}")
        return ip
    except Exception as e:
        logger.error(f"❌ [{account['name']}] فشل البروكسي: {e}")
        return None

def do_login(session, account, retries=3):
    for attempt in range(retries):
        try:
            res = session.post(URLS["login"], json={"email": account["email"], "password": account["password"]}, timeout=15)
            if res.status_code in [200, 201, 204]:
                return True
            logger.warning(f"⚠️ [{account['name']}] فشل الدخول ({res.status_code}) - محاولة {attempt+1}/{retries}")
            time.sleep(5)
        except Exception as e:
            logger.warning(f"⚠️ [{account['name']}] خطأ: {e}")
            time.sleep(5)
    return False

def sleep_until(target_time, session, ping_url):
    while True:
        remaining = target_time - time.time()
        if remaining <= 0:
            return
        if remaining > 65:
            time.sleep(60)
            try: session.get(ping_url, timeout=5)
            except: pass
        else:
            time.sleep(remaining + 0.2)
            return

# ================== الرافعة ==================
def faucet_worker(account, initial_delay):
    acc_name = account["name"]
    time.sleep(initial_delay)

    session = requests.Session()
    session.headers.update(account["headers"])
    setup_proxy(session, account)
    test_proxy_ip(session, account)

    if not do_login(session, account):
        logger.error(f"❌ [{acc_name}] فشل الدخول")
        return

    logger.info(f"✅ [{acc_name}] الرافعة مفعلة")

    while True:
        try:
            session.headers.update({"Referer": "https://buxu.me/faucet"})
            payload = {"action": "START", "requestId": str(uuid.uuid4()), "token": ""}
            req_time = time.time()
            res = session.post(URLS["faucet"], json=payload, timeout=15)
            data = res.json()

            gate = data.get("gate", {})
            streak = gate.get("streak", "?")

            if res.status_code in [200, 201]:
                amt = data.get("round", {}).get("amount", 0) / 1000000.0
                logger.info(f"💰 [{acc_name}] ربحت: {amt:.6f} ₽ | سلسلة: {streak}")
            elif res.status_code == 429 and "gate" in data:
                logger.info(f"⏳ [{acc_name}] انتظار | سلسلة: {streak}")
            elif gate.get("captchaRequired"):
                logger.warning(f"⚠️ [{acc_name}] حظر! سلسلة: {streak} → انتظار {CAPTCHA_WAIT}ث")
                time.sleep(CAPTCHA_WAIT)
                continue
            else:
                logger.warning(f"⚠️ [{acc_name}] رد غير متوقع ({res.status_code}): {data}")
                time.sleep(30)
                continue

            if "readyAt" in gate:
                next_ready = (gate["readyAt"] / 1000.0) + 3.0
            else:
                next_ready = req_time + FAUCET_CYCLE

            wait_s = next_ready - time.time()
            logger.info(f"💤 [{acc_name}] بعد {wait_s:.0f}ث")
            sleep_until(next_ready, session, URLS["ping"])

        except Exception as e:
            logger.error(f"❌ [{acc_name}] خطأ: {e}")
            time.sleep(15)

# ================== المهام ==================
def tasks_worker(account, initial_delay):
    acc_name = account["name"]
    time.sleep(initial_delay)

    session = requests.Session()
    session.headers.update(account["headers"])
    setup_proxy(session, account)

    if not do_login(session, account):
        logger.error(f"❌ [{acc_name}] فشل الدخول - المهام")
        return

    logger.info(f"✅ [{acc_name}] المهام مفعلة")
    next_cycle_time = time.time()

    while True:
        try:
            session.headers.update({"Referer": "https://buxu.me/tasks"})
            logger.info(f"🔍 [{acc_name}] فحص المهام...")

            active_res = session.get(URLS["active"], timeout=15)
            if active_res.status_code == 200:
                visits = active_res.json().get("visits", [])
                for v in visits:
                    t_id = v.get("taskId")
                    v_id = v.get("visitId")
                    duration = v.get("durationSeconds", 30)
                    logger.info(f"🔧 [{acc_name}] مهمة معلقة...")
                    session.post(f"https://buxu.me/api/tasks/{t_id}/timer", json={"visitId": v_id, "action": "RESUME"}, timeout=15)
                    time.sleep(duration + 3)
                    for _ in range(3):
                        fin = session.post(f"https://buxu.me/api/tasks/{t_id}/complete", json={}, timeout=15)
                        if fin.status_code == 200: break
                        time.sleep(5)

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
                        if start_res.status_code not in [200, 201]: continue
                        v_id = start_res.json().get("visitId")
                        session.post(f"https://buxu.me/api/tasks/{t_id}/timer", json={"visitId": v_id, "action": "RESUME"}, timeout=15)
                        logger.info(f"⏳ [{acc_name}] انتظار {duration}ث")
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

        next_cycle_time += TASKS_CYCLE
        if next_cycle_time < time.time():
            next_cycle_time = time.time() + TASKS_CYCLE
        wait_s = next_cycle_time - time.time()
        logger.info(f"💤 [{acc_name}] المهام بعد {wait_s:.0f}ث")
        sleep_until(next_cycle_time, session, URLS["ping"])

# ================== التشغيل ==================
if __name__ == "__main__":
    n = len(ACCOUNTS)
    faucet_stagger = FAUCET_CYCLE / n
    tasks_stagger  = TASKS_CYCLE / n

    print("="*70)
    print(f"🌐 نظام {n} حسابات (8 بروكسي + 1 IP محلي)".center(70))
    print("="*70)

    print("\n📋 توزيع البروكسي:")
    for acc in ACCOUNTS:
        cfg = PROXY_CONFIGS.get(acc["email"])
        if cfg is None:
            print(f"   {acc['name']:15} → 🔓 IP محلي")
        else:
            print(f"   {acc['name']:15} → 🌐 {cfg['ip']:22} ({cfg['sub']})")

    print("\n" + "="*70 + "\n")

    threads = []
    for i, acc in enumerate(ACCOUNTS):
        t_f = threading.Thread(target=faucet_worker, args=(acc, i * faucet_stagger), name=f"{acc['name']}-Faucet", daemon=True)
        t_t = threading.Thread(target=tasks_worker, args=(acc, i * tasks_stagger), name=f"{acc['name']}-Tasks", daemon=True)
        threads.extend([t_f, t_t])

    for t in threads:
        t.start()
        time.sleep(0.1)

    try:
        for t in threads:
            t.join()
    except KeyboardInterrupt:
        print("\n🛑 إيقاف يدوي")