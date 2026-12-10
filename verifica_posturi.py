"""Verifica posturile noi de pe posturi.gov.ro (judetul Sibiu) si trimite mesaj pe Telegram.

Variabile de mediu:
  TELEGRAM_TOKEN    - token-ul botului (de la @BotFather)
  TELEGRAM_CHAT_ID  - id-ul conversatiei tale cu botul
  DRY_RUN=1         - (optional) nu trimite nimic, doar afiseaza mesajele
Posturile deja vazute se tin in posturi-vazute.json.
"""

import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

URL = "https://posturi.gov.ro/judet/sibiu/"
STATE_FILE = Path(__file__).with_name("posturi-vazute.json")
MAX_SEEN = 2000
UA = "Mozilla/5.0 (posturi-monitor)"


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", errors="replace")


def clean(s: str) -> str:
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def parse(page: str) -> list[dict]:
    posts = []
    for m in re.finditer(r'(?s)<a class="pg-card[^"]*"\s+href="([^"]+)".*?</a>', page):
        block = m.group(0)

        def get(pat: str) -> str:
            g = re.search(pat, block, re.S)
            return clean(g.group(1)) if g else ""

        posts.append({
            "url": m.group(1),
            "titlu": get(r'class="pg-card-h"[^>]*>(.*?)</div>'),
            "inst": get(r'class="pg-card-inst">(.*?)</div>'),
            "oras": get(r'pg-card-city">.*?<span>(.*?)</span>'),
            "data": get(r'Data public[^:]*:\s*([0-9.]+)'),
        })
    return posts


def send_telegram(text: str) -> None:
    if os.environ.get("DRY_RUN"):
        print("--- MESAJ (dry run) ---\n" + text + "\n")
        return
    token = os.environ["TELEGRAM_TOKEN"]
    chat_id = os.environ["TELEGRAM_CHAT_ID"]
    data = urllib.parse.urlencode({
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": "true",
    }).encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=data)
    with urllib.request.urlopen(req, timeout=30) as r:
        if json.load(r).get("ok") is not True:
            raise RuntimeError("Telegram a refuzat mesajul")


def format_post(p: dict) -> str:
    e = html.escape
    loc = ", ".join(x for x in (p["inst"], p["oras"]) if x)
    return (f'• <a href="{e(p["url"], quote=True)}">{e(p["titlu"] or p["url"])}</a>\n'
            f'  {e(loc)}' + (f' — {e(p["data"])}' if p["data"] else ""))


def send_in_chunks(header: str, items: list[str]) -> None:
    # Telegram accepta maxim 4096 caractere pe mesaj
    msg = header
    for it in items:
        if len(msg) + len(it) + 2 > 3900:
            send_telegram(msg)
            msg = "(continuare)"
        msg += "\n\n" + it
    send_telegram(msg)


def main() -> int:
    posts = parse(fetch(URL))
    if not posts:
        print("Niciun post gasit pe pagina - poate s-a schimbat structura site-ului.")
        return 1

    first_run = not STATE_FILE.exists()
    seen = [] if first_run else json.loads(STATE_FILE.read_text(encoding="utf-8"))
    seen_set = set(seen)
    new = [p for p in posts if p["url"] not in seen_set]

    all_urls = list(dict.fromkeys([p["url"] for p in posts] + seen))[:MAX_SEEN]
    STATE_FILE.write_text(json.dumps(all_urls, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    if first_run:
        send_telegram(f"✅ Monitorizarea posturilor din Sibiu a pornit.\n"
                      f"Am salvat {len(posts)} posturi existente; de acum primești mesaj doar pentru cele noi.")
        print(f"Prima rulare: {len(posts)} posturi salvate.")
        return 0

    if new:
        header = (f"🆕 <b>{len(new)} {'post nou' if len(new) == 1 else 'posturi noi'} în Sibiu</b>"
                  f' (<a href="{URL}">vezi toate</a>)')
        send_in_chunks(header, [format_post(p) for p in new])
        print(f"{len(new)} posturi noi trimise.")
    else:
        print(f"Nimic nou ({len(posts)} posturi pe pagina).")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
