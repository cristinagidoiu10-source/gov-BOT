"""Verifica posturile noi de pe posturi.gov.ro pentru un judet (si optional anumite orase)
si trimite mesaj pe Telegram.

Variabile de mediu:
  JUDET             - judetul (ex. "sibiu", "Cluj", "Bistrița-Năsăud"). Implicit: sibiu
  ORAS              - (optional) doar posturile din aceste orase, separate prin virgula
                      (ex. "Sibiu, Mediaș"). Gol = tot judetul.
  TELEGRAM_TOKEN    - token-ul botului (de la @BotFather)
  TELEGRAM_CHAT_ID  - id-ul conversatiei tale cu botul
  DRY_RUN=1         - (optional) nu trimite nimic, doar afiseaza mesajele
Posturile deja vazute se tin in posturi-vazute-<judet>[-<orase>].json.
"""

import html
import json
import os
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE = "https://posturi.gov.ro/judet/{}/"
HERE = Path(__file__).parent
MAX_SEEN = 2000
UA = "Mozilla/5.0 (posturi-monitor)"

JUDETE = {
    "alba": "Alba", "arad": "Arad", "arges": "Argeș", "bacau": "Bacău", "bihor": "Bihor",
    "bistrita-nasaud": "Bistrița-Năsăud", "botosani": "Botoșani", "braila": "Brăila",
    "brasov": "Brașov", "bucuresti": "București", "buzau": "Buzău", "calarasi": "Călărași",
    "caras-severin": "Caraș-Severin", "cluj": "Cluj", "constanta": "Constanța",
    "covasna": "Covasna", "dambovita": "Dâmbovița", "dolj": "Dolj", "galati": "Galați",
    "giurgiu": "Giurgiu", "gorj": "Gorj", "harghita": "Harghita", "hunedoara": "Hunedoara",
    "ialomita": "Ialomița", "iasi": "Iași", "ilfov": "Ilfov", "maramures": "Maramureș",
    "mehedinti": "Mehedinți", "mures": "Mureș", "neamt": "Neamț", "olt": "Olt",
    "prahova": "Prahova", "salaj": "Sălaj", "satu-mare": "Satu Mare", "sibiu": "Sibiu",
    "suceava": "Suceava", "teleorman": "Teleorman", "timis": "Timiș", "tulcea": "Tulcea",
    "valcea": "Vâlcea", "vaslui": "Vaslui", "vrancea": "Vrancea",
}


def norm(s: str) -> str:
    """'Bistrița Năsăud' -> 'bistrita-nasaud', 'MEDIAŞ' -> 'medias'."""
    s = unicodedata.normalize("NFKD", s.strip().lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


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


def oras_din_card(text: str) -> str:
    """'MEDIAŞ, Sibiu' -> 'medias'. Unele posturi au doar judetul ('Sibiu')."""
    return norm(text.split(",")[0]) if text else ""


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
    judet = norm(os.environ.get("JUDET") or "sibiu")
    if judet not in JUDETE:
        print(f"Judet necunoscut: {os.environ.get('JUDET')!r}. Valori posibile:\n  " + ", ".join(JUDETE))
        return 1
    orase_txt = [o.strip() for o in (os.environ.get("ORAS") or "").split(",") if o.strip()]
    orase = {norm(o) for o in orase_txt}

    nume_loc = ", ".join(orase_txt) + f" (jud. {JUDETE[judet]})" if orase else JUDETE[judet]
    url = BASE.format(judet)

    key = judet + ("-" + "-".join(sorted(orase)) if orase else "")
    state_file = HERE / f"posturi-vazute-{key}.json"
    legacy = HERE / "posturi-vazute.json"   # versiunea veche, doar pentru Sibiu
    if key == "sibiu" and legacy.exists() and not state_file.exists():
        legacy.rename(state_file)

    try:
        posts = parse(fetch(url))
    except urllib.error.HTTPError as e:
        print(f"Eroare HTTP {e.code} la {url}")
        return 1
    if not posts:
        print(f"Niciun post gasit pe {url} - poate s-a schimbat structura site-ului.")
        return 1
    print(f"{len(posts)} posturi pe pagina judetului {JUDETE[judet]}.")

    if orase:
        posts = [p for p in posts if oras_din_card(p["oras"]) in orase]
        print(f"{len(posts)} dupa filtrul de oras: {', '.join(orase_txt)}.")

    first_run = not state_file.exists()
    seen = [] if first_run else json.loads(state_file.read_text(encoding="utf-8"))
    seen_set = set(seen)
    new = [p for p in posts if p["url"] not in seen_set]

    all_urls = list(dict.fromkeys([p["url"] for p in posts] + seen))[:MAX_SEEN]
    state_file.write_text(json.dumps(all_urls, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    if first_run:
        send_telegram(f"✅ Monitorizarea posturilor din {html.escape(nume_loc)} a pornit.\n"
                      f"Am salvat {len(posts)} posturi existente; de acum primești mesaj doar pentru cele noi.")
        print(f"Prima rulare: {len(posts)} posturi salvate in {state_file.name}.")
        return 0

    if new:
        header = (f"🆕 <b>{len(new)} {'post nou' if len(new) == 1 else 'posturi noi'}"
                  f" în {html.escape(nume_loc)}</b> (<a href=\"{url}\">vezi toate</a>)")
        send_in_chunks(header, [format_post(p) for p in new])
        print(f"{len(new)} posturi noi trimise.")
    else:
        print("Nimic nou.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
