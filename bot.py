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

HISTORY_FILE = "history.json"
RANK_FILE = "rank.json"

PHPSESSID = "g5cirmdbb1jlukmpsst04kn1ah"
FSG = "06201c600e98e2fb54f7a1b15f63ffc8bb90130ff948a81f7dd156d3a25e3418"

# ===== STATUS =====
def get_status(minutes):
    if minutes >= 300:
        return "🟢"
    elif minutes >= 60:
        return "🟡"
    else:
        return "🔴"

# ===== TIME AGO =====
def time_ago(last_seen):
    try:
        dt = datetime.strptime(last_seen, "%Y-%m-%d %H:%M:%S")
        diff = datetime.now() - dt

        minutes = int(diff.total_seconds() / 60)
        hours = int(minutes / 60)
        days = int(hours / 24)

        if minutes < 60:
            return f"{minutes}m"
        elif hours < 24:
            return f"{hours}h"
        else:
            return f"{days}d"
    except:
        return "?"

# ===== DATA =====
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

# ===== WYKRES TOP (KOLOROWY) =====
def make_chart(data):
    names = []
    hours = []
    colors = []

    for i, (name, minutes, _) in enumerate(data[:10]):
        names.append(name)
        hours.append(minutes / 60)

        if i == 0:
            colors.append("gold")
        elif minutes >= 300:
            colors.append("green")
        elif minutes >= 60:
            colors.append("orange")
        else:
            colors.append("red")

    plt.figure()
    plt.barh(names[::-1], hours[::-1], color=colors[::-1])
    plt.xlabel("Godziny")
    plt.title("TOP 10")
    plt.tight_layout()
    plt.savefig("chart.png")
    plt.close()

# ===== WYKRES TYGODNIOWY =====
def make_week_chart(data):
    names = []
    hours = []
    colors = []

    for i, (name, minutes, _) in enumerate(data[:10]):
        names.append(name)
        h = minutes / 60
        hours.append(h)

        if i == 0:
            colors.append("gold")
        elif minutes >= 300:
            colors.append("green")
        elif minutes >= 60:
            colors.append("orange")
        else:
            colors.append("red")

    plt.figure()
    plt.plot(names, hours, linestyle='--')
    plt.scatter(names, hours, c=colors, s=80)

    if names:
        plt.scatter(names[0], hours[0], c="gold", s=200, edgecolors="black")
        plt.text(names[0], hours[0], " MVP")

    plt.xticks(rotation=45)
    plt.title("Trend tygodniowy")
    plt.tight_layout()
    plt.savefig("week.png")
    plt.close()

# ===== HISTORIA =====
def save_history(data):
    entry = {
        "time": datetime.now().strftime("%Y-%m-%d"),
        "total": sum(x[1] for x in data)
    }

    if not os.path.exists(HISTORY_FILE):
        json.dump([entry], open(HISTORY_FILE,"w"), indent=2)
    else:
        hist = json.load(open(HISTORY_FILE))
        hist.append(entry)
        json.dump(hist[-30:], open(HISTORY_FILE,"w"), indent=2)

# ===== MIESIĘCZNY =====
def make_month_chart():
    if not os.path.exists(HISTORY_FILE):
        return

    hist = json.load(open(HISTORY_FILE))
    dates = [x["time"] for x in hist if "total" in x]
    values = [x["total"]/60 for x in hist if "total" in x]

    if not values:
        return

    plt.figure()
    plt.plot(dates, values)
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig("month.png")
    plt.close()

# ===== ZMIANY =====
def analyze_changes(data):
    changes_map = {}
    new_rank = {name: i for i, (name, _, _) in enumerate(data)}

    if os.path.exists(RANK_FILE):
        old = json.load(open(RANK_FILE))
        for name in new_rank:
            if name in old:
                diff = old[name] - new_rank[name]
                if diff > 0:
                    changes_map[name] = f"▲{diff}"
                elif diff < 0:
                    changes_map[name] = f"▼{abs(diff)}"
                else:
                    changes_map[name] = "•"
            else:
                changes_map[name] = "🆕"
    else:
        for name in new_rank:
            changes_map[name] = "•"

    json.dump(new_rank, open(RANK_FILE, "w"), indent=2)
    return changes_map

# ===== EMBED =====
def build_embed(data, changes_map):
    lines = []

    for i, (name, minutes, last_seen) in enumerate(data[:20]):
        h = minutes // 60
        m = minutes % 60

        status = get_status(minutes) + " "
        change = f"{changes_map.get(name, '•'):<3}"
        ago = time_ago(last_seen)

        medal = ["🥇","🥈","🥉"][i] if i < 3 else f"{i+1:>2}."

        line = f"{medal} {name:<12} | {h:>2}h {m:02}m | {status}| {change}| {ago}"
        lines.append(line)

    table = "```" + "\n".join(lines) + "```"

    mvp = f"🏆 {data[0][0]} — {data[0][1]//60}h {data[0][1]%60}m" if data else "Brak"

    embed = {
        "title": "🏆 FS25 REKRU FREKWENCJA",
        "description": table,
        "color": 5763719,
        "fields": [
            {"name": "🔥 MVP tygodnia", "value": mvp, "inline": False}
        ],
        "footer": {
            "text": datetime.now().strftime('%d.%m.%Y %H:%M')
        }
    }

    return embed

# ===== SEND =====
def send(embed):
    files = {}

    for f in ["chart.png","week.png","month.png"]:
        if os.path.exists(f):
            files[f] = (f, open(f,"rb"))

    requests.post(
        WEBHOOK,
        data={"payload_json": json.dumps({"embeds":[embed]})},
        files=files
    )

# ===== START =====
print("🔄 Aktualizacja...")

data = get_data()
make_chart(data)
make_week_chart(data)
save_history(data)
make_month_chart()

changes = analyze_changes(data)
embed = build_embed(data, changes)
send(embed)

print("✅ Gotowe")
input("ENTER...")