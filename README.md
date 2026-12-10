# Monitorizare posturi Sibiu → Telegram

Verifică zilnic https://posturi.gov.ro/judet/sibiu/ și trimite mesaj pe Telegram când apar posturi noi.
Rulează gratuit pe GitHub Actions, la 08:00 ora României (09:00 vara). GitHub poate întârzia rularea cu câteva minute.

Fișiere:
- `verifica_posturi.py`: scriptul care face verificarea
- `.github/workflows/verifica-posturi.yml`: programarea zilnică
- `posturi-vazute.json`: se creează automat la prima rulare (lista posturilor deja văzute)

---

## Pasul 1: Creează botul Telegram (5 min)

1. În Telegram, caută **@BotFather** (are bifă albastră) și scrie-i `/newbot`.
2. Dă-i un nume (ex. `Posturi Sibiu`) și un username care se termină în `bot` (ex. `posturi_sibiu_ana_bot`).
3. BotFather îți dă un **token**, de forma `123456789:AAH...`. Păstrează-l secret.
4. Caută botul tău după username, deschide conversația și apasă **Start** (sau scrie orice mesaj).
5. Află **chat id**-ul tău: deschide în browser adresa de mai jos, cu token-ul tău în loc de `<TOKEN>`:
   `https://api.telegram.org/bot<TOKEN>/getUpdates`
   Caută în text `"chat":{"id":` și notează numărul de după (ex. `987654321`).
   Dacă vezi doar `"result":[]`, mai trimite un mesaj botului și reîncarcă pagina.

## Pasul 2: Creează repository-ul pe GitHub

1. Fă-ți cont pe https://github.com (gratuit), dacă nu ai deja.
2. Click pe **+** (sus-dreapta) → **New repository**. Nume: `posturi-sibiu`. Poate fi **Private**. Apoi **Create repository**.
3. Pe pagina repository-ului: **uploading an existing file** (sau **Add file → Upload files**). Trage `verifica_posturi.py` și `README.md`, apoi **Commit changes**.
4. Workflow-ul trebuie pus în folderul `.github/workflows`. Cel mai sigur:
   **Add file → Create new file**. La nume scrie exact `.github/workflows/verifica-posturi.yml`
   (folderele se creează singure când scrii `/`). Copiază acolo conținutul fișierului `verifica-posturi.yml`, apoi **Commit changes**.

## Pasul 3: Pune token-ul și chat id-ul ca secrete

În repository: **Settings → Secrets and variables → Actions → New repository secret**. Adaugă două secrete:

| Name               | Secret                          |
|--------------------|---------------------------------|
| `TELEGRAM_TOKEN`   | token-ul de la BotFather        |
| `TELEGRAM_CHAT_ID` | numărul de la pasul 1.5         |

Secretele nu sunt vizibile nimănui, nici în loguri.

## Pasul 4: Prima rulare (test)

1. Tab-ul **Actions**. Dacă îți cere, apasă butonul verde de activare a workflow-urilor.
2. Click pe **Verifica posturi Sibiu** → **Run workflow** → **Run workflow**.
3. După ~30 de secunde ar trebui să primești pe Telegram:
   *„✅ Monitorizarea posturilor din Sibiu a pornit…”*
4. De acum rulează singur zilnic și îți scrie doar când apare ceva nou.

## Dacă ceva nu merge

- **Rularea e roșie (eșuată):** GitHub îți trimite și email. Click pe rulare → pasul roșu ca să vezi eroarea.
  - `HTTP Error 403` / `timed out` la descărcarea paginii: site-ul blochează serverele GitHub (din SUA).
    În cazul ăsta varianta cu scriptul pe calculator (Task Scheduler) e soluția.
  - `KeyError: 'TELEGRAM_TOKEN'` sau `HTTP Error 401/400` de la Telegram: verifică numele și valorile secretelor.
  - Eroare la pasul „Salveaza lista”: **Settings → Actions → General → Workflow permissions** → bifează **Read and write permissions**.
  - `Niciun post gasit pe pagina`: site-ul și-a schimbat structura; scriptul trebuie actualizat.
- **Altă oră:** schimbă linia `cron` din workflow. Ora e în UTC: `"0 5 * * *"` = 07:00 iarna.
  Pentru de două ori pe zi: `"0 6,15 * * *"`.
- GitHub oprește rularea programată dacă repository-ul nu are nicio activitate 60 de zile.
  Workflow-ul salvează lista de posturi la fiecare post nou, deci rămâne activ cât timp apar posturi.
  Dacă primești totuși email că a fost dezactivat, intră la **Actions** și reactivează-l.
