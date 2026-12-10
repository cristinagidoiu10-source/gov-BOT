# gov-BOT: posturi noi de pe posturi.gov.ro pe Telegram

Verifică zilnic [posturi.gov.ro](https://posturi.gov.ro) pentru **județul tău** (opțional doar anumite **orașe**)
și îți trimite mesaj pe Telegram când apar posturi noi, cu link direct spre fiecare anunț.

Rulează gratuit pe GitHub Actions, la 08:00 ora României (09:00 vara). Calculatorul tău poate fi închis.
Implicit urmărește **județul Sibiu**.

Fișiere:
- `verifica_posturi.py`: scriptul care face verificarea (doar Python standard, fără pachete)
- `.github/workflows/verifica-posturi.yml`: programarea zilnică
- `posturi-vazute-<judet>.json`: se creează automat (lista posturilor deja văzute)

---

## Vrei să-l folosești și tu?

Ai nevoie de un cont GitHub (gratuit) și de Telegram. Durează ~10 minute.

### Pasul 1: Copiază repository-ul

Sus pe pagina repository-ului: **Fork → Create fork**.
Apoi în fork-ul tău: tab-ul **Actions** → **I understand my workflows, go ahead and enable them**.
GitHub nu pornește automat workflow-urile programate într-un fork, deci pasul ăsta e obligatoriu.

### Pasul 2: Creează botul Telegram

1. În Telegram, caută **@BotFather** (are bifă albastră) și scrie-i `/newbot`.
2. Dă-i un nume (ex. `Posturi Cluj`) și un username care se termină în `bot`.
3. BotFather îți dă un **token**, de forma `123456789:AAH...`. Nu-l pune nicăieri altundeva decât în GitHub, la pasul 3.
4. Deschide conversația cu botul tău și apasă **Start**. Altfel botul nu are voie să-ți scrie.
5. Află **id-ul tău**: caută **@userinfobot**, apasă **Start**, iar el îți răspunde cu `Id: 123456789`.
   Atenție: e id-ul **tău**, nu al botului. Id-ul botului e prima parte din token și nu e bun aici.

### Pasul 3: Pune token-ul și id-ul ca secrete

În fork-ul tău: **Settings → Secrets and variables → Actions → tab-ul Secrets → New repository secret**:

| Name               | Secret                          |
|--------------------|---------------------------------|
| `TELEGRAM_TOKEN`   | token-ul de la BotFather        |
| `TELEGRAM_CHAT_ID` | id-ul tău de la @userinfobot    |

Secretele nu le vede nimeni, nici în loguri, nici într-un repository public.

### Pasul 4: Alege județul și orașele

Pe aceeași pagină: **tab-ul Variables → New repository variable**:

| Name    | Value (exemple)               | Ce face                                                        |
|---------|-------------------------------|----------------------------------------------------------------|
| `JUDET` | `cluj`, `Brașov`, `bucuresti` | Județul urmărit. Dacă lipsește, se folosește **sibiu**.        |
| `ORAS`  | `Cluj-Napoca` sau `Sibiu, Mediaș` | *Opțional.* Doar posturile din aceste orașe, separate prin virgulă. Fără ea primești tot județul. |

Poți scrie cu sau fără diacritice și cu orice litere mari/mici (`Brașov` = `brasov` = `BRASOV`).

Județe acceptate: alba, arad, arges, bacau, bihor, bistrita-nasaud, botosani, braila, brasov, bucuresti,
buzau, calarasi, caras-severin, cluj, constanta, covasna, dambovita, dolj, galati, giurgiu, gorj,
harghita, hunedoara, ialomita, iasi, ilfov, maramures, mehedinti, mures, neamt, olt, prahova, salaj,
satu-mare, sibiu, suceava, teleorman, timis, tulcea, valcea, vaslui, vrancea.

> Site-ul filtrează doar pe județ, așa că filtrul de oraș e aplicat de script pe posturile județului.
> Unele anunțuri au trecut doar județul, fără oraș (ex. „Sibiu”). Ele trec de filtru doar dacă
> ai pus în `ORAS` chiar numele reședinței (ex. `Sibiu`).

### Pasul 5: Prima rulare (test)

1. Tab-ul **Actions** → **Verifica posturi noi** → **Run workflow** → **Run workflow**.
2. În ~1 minut primești pe Telegram: *„✅ Monitorizarea posturilor din … a pornit.”*
3. De acum rulează singur zilnic și îți scrie doar când apare ceva nou.

Dacă schimbi mai târziu `JUDET` sau `ORAS`, la următoarea rulare primești din nou mesajul ✅.
Posturile existente pentru noua alegere se salvează ca referință, ca să nu primești zeci de mesaje deodată.

---

## Dacă ceva nu merge

Când o rulare eșuează, GitHub îți trimite email. Click pe rulare → pasul roșu ca să vezi eroarea:

- `Judet necunoscut`: verifică variabila `JUDET` în lista de mai sus.
- `KeyError: 'TELEGRAM_TOKEN'`: lipsește un secret sau are alt nume.
- `HTTP Error 401` de la Telegram: token greșit sau revocat. `HTTP Error 400`: id greșit sau n-ai apăsat Start la bot.
- Eroare la pasul „Salveaza lista”: **Settings → Actions → General → Workflow permissions → Read and write permissions**.
- `Niciun post gasit`: site-ul și-a schimbat structura și scriptul trebuie actualizat.
- **Ai filtru de oraș și nu primești nimic:** verifică pe site cum e scris orașul pe anunțuri (ex. `CLUJ-NAPOCA`).

**Altă oră:** schimbă linia `cron` din `.github/workflows/verifica-posturi.yml`. Ora e în UTC:
`"0 5 * * *"` = 07:00 iarna; `"0 6,15 * * *"` = de două ori pe zi.

**60 de zile fără activitate:** GitHub oprește rularea programată într-un repository public fără activitate 60 de zile.
Workflow-ul salvează lista la fiecare post nou, deci rămâne activ cât timp apar posturi.
Dacă primești totuși email că a fost dezactivat, intră la **Actions** și reactivează-l.

## Rulare locală (opțional)

```powershell
$env:JUDET = "cluj"; $env:DRY_RUN = "1"; python verifica_posturi.py
```

Cu `DRY_RUN=1` mesajele doar se afișează, nu se trimit pe Telegram.
