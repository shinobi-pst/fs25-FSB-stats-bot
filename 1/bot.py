from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
import requests
import time
from datetime import datetime
import json
import os
import matplotlib.pyplot as plt

# ===== KONFIG =====
URL = "https://www.farmsimgame.com/PlayerData/4418/Week"
WEBHOOK = "https://discord.com/api/webhooks/1488271520185978990/yJ9VUBF5TLccSOZPJiWnsYmySBh2fP8RQu3X8JKJ53bd1FWqkL1kGcH-ttEua5pKk845"

PHPSESSID = "g5cirmdbb1jlukmpsst04kn1ah"
FSG = "06201c600e98e2fb54f7a1b15f63ffc8bb90130ff948a81f7dd156d3a25e3418"

MSG_FILE = "msg_id.txt"

# ===== POBIERANIE =====
def get_data():
    options = webdriver.ChromeOptions()
    options.add_argument("--headless")

    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

    driver.get("https://www.farmsimgame.com")
    driver.add_cookie({"name": "PHPSESSID", "value": PHPSESSID})
    driver.add_cookie({"name": "fsg_auth_session", "value": FSG})

    driver.get(URL)
    time.sleep(6)

    rows = driver.execute_script("""
    return Array.from(document.querySelectorAll('table tbody tr')).map(tr =>
        Array.from(tr.querySelectorAll('td')).map(td => td.innerText)
    );
    """)

    driver.quit()

    data = []

    for row in rows:
        if len(row) < 7:
            continue

        name = row[0]
        week_total = row[-2]
        last_seen = row[-1]

        if "h" in week_total:
            try:
                h = int(week_total.split("h")[0])
                m = int(week_total.split("h")[1].replace("m", ""))

                minutes = h * 60 + m
                data.append([name, minutes, last_seen])
            except:
                pass

    data.sort(key=lambda x: x[1], reverse=True)
    return data

# ===== WYKRES =====
def make_chart(data):
    names = [x[0] for x in data[:10]]
    hours = [x[1] / 60 for x in data[:10]]

    plt.figure()
    plt.barh(names[::-1], hours[::-1])
    plt.xlabel("Godziny")
    plt.title("TOP 10 graczy (tydzień)")

    plt.savefig("chart.png")
    plt.close()

# ===== EMBED =====
def build_embed(data):
    total_minutes = sum(x[1] for x in data)

    desc = ""

    for i, (name, minutes, last_seen) in enumerate(data[:10]):
        h = minutes // 60
        m = minutes % 60

        medal = ["🥇", "🥈", "🥉"][i] if i < 3 else f"{i+1}."
        check = " ✅" if minutes >= 300 else ""

        try:
            last_seen_dt = datetime.strptime(last_seen, "%Y-%m-%d %H:%M:%S")
            diff_days = (datetime.now() - last_seen_dt).days
            alert = " ❗❗❗" if diff_days > 7 else ""
        except:
            alert = ""

        desc += f"{medal} **{name}** — {h}h {m}m{check}\n"
        desc += f"🕒 {last_seen}{alert}\n\n"

    total_h = total_minutes // 60
    total_m = total_minutes % 60

    embed = {
        "title": "🏆 FS25 TOP 10 + wykres",
        "description": desc,
        "color": 65280,
        "image": {"url": "attachment://chart.png"},
        "footer": {
            "text": f"Suma tygodnia: {total_h}h {total_m}m | {datetime.now().strftime('%d.%m.%Y %H:%M')}"
        }
    }

    return embed

# ===== WYSYŁKA =====
def send(embed):
    files = {"file": open("chart.png", "rb")}
    payload = {"embeds": [embed]}

    requests.post(WEBHOOK, data={"payload_json": json.dumps(payload)}, files=files)

# ===== LOOP =====
while True:
    print("🔄 Aktualizacja...")

    data = get_data()
    make_chart(data)
    embed = build_embed(data)
    send(embed)

    print("⏱ Czekam 1h...\n")
    time.sleep(3600)