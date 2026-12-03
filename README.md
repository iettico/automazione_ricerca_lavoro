# Job Watcher

Controlla le bacheche di lavoro nel gaming e manda su Telegram i nuovi annunci adatti a un profilo junior.
Gira su GitHub Actions: il PC può restare spento.

## Struttura

```
├── main.py                  # orchestrazione
├── config.json              # siti, keyword, opzioni
├── seen_jobs.json           # annunci già visti (aggiornato dal workflow)
├── requirements.txt
├── requirements-playwright.txt   # solo se un sito usa "fetcher": "playwright"
├── core/                    # http, filtri, estrazione dati, stato, Telegram, filtro AI
├── scrapers/                # un modulo per sito: se cambia l'HTML modifichi solo quello
├── tests/test_core.py
└── .github/workflows/job_watcher.yml
```

## Siti

| Sito | Stato |
|---|---|
| Work With Indies, Remote Game Jobs, DevQuest, GamesIndustry.biz, ArtStation, GrackleHQ, GameJobs.co | attivi |
| InGame Job, SGDA Svizzera, Games-Career, PocketGamer.biz, itch.io, Remote OK | aggiunti, attivi |
| Studi: Scopely, Riot, Epic, Supercell, Ubisoft, Gameloft, CD PROJEKT RED, Keywords, Larian, Dream Games, Remedy, Nordeus, Rockstar, Insomniac, Naughty Dog, Roblox, 2K, Digital Extremes, Bethesda, Wildlife | aggiunti, attivi |
| GameJobs.work | non aggiunto: la pagina mostra solo 3 annunci senza JavaScript |
| Hitmarker | **non attivo**: verifica anti-bot Cloudflare |
| Games Jobs Direct | **non attivo**: risponde 403 |
| Game Developer Jobs | **non attivo**: certificato HTTPS non valido |

Per i tre non attivi crea gli avvisi email direttamente sul sito, se li offre. Il sistema non aggira i blocchi.

## Attivazione

### 1. Crea il bot Telegram
1. Su Telegram apri **@BotFather**, invia `/newbot`, scegli nome e username (deve finire in `bot`).
2. Copia il **token** che ti restituisce. È una password: non scriverlo nei file del progetto.
3. Apri la chat con il tuo nuovo bot e premi **Avvia** (o invia un messaggio qualsiasi).
4. Nel browser apri `https://api.telegram.org/bot<IL_TUO_TOKEN>/getUpdates` e copia il numero in `"chat":{"id": ...}`.
   Se la risposta è vuota, invia un altro messaggio al bot e ricarica.

### 2. Carica il progetto su GitHub
Crea un repository vuoto su github.com, poi dalla cartella del progetto:

```powershell
git init -b main
```
```powershell
git add .
```
```powershell
git commit -m "Job Watcher"
```
```powershell
git remote add origin https://github.com/TUO_UTENTE/job-watcher.git
```
```powershell
git push -u origin main
```

**Pubblico o privato?** Un controllo ogni 15 minuti sono circa 2.900 esecuzioni al mese. Sul PC un'esecuzione
dura circa 1 minuto (di più quando legge GrackleHQ o trova annunci nuovi); su GitHub stimo 2-4 minuti con la
preparazione. Per quanto ne so, i repository privati gratuiti hanno 2.000 minuti mensili (verifica nella pagina
Billing), quindi non bastano; quelli pubblici non hanno questo limite. Con un repository pubblico i Secrets
restano segreti, ma `config.json` (keyword e profilo) e `seen_jobs.json` sono visibili a tutti.
Se lo vuoi privato, nel workflow usa `cron: "7 */2 * * *"` (ogni 2 ore) e controlla i consumi dopo qualche giorno.

`seen_jobs.json` pesa circa 700 KB e viene committato spesso: la cronologia del repository crescerà.

### 3. Inserisci i Secrets
Repository → **Settings → Secrets and variables → Actions → New repository secret**:

| Nome | Valore |
|---|---|
| `TELEGRAM_BOT_TOKEN` | il token di BotFather |
| `TELEGRAM_CHAT_ID` | il tuo chat id |
| `ANTHROPIC_API_KEY` | solo se attivi il filtro AI |

### 4. Attiva
1. Scheda **Actions** → abilita i workflow se richiesto.
2. **Job Watcher → Run workflow**, spunta "Invia solo un messaggio di prova": deve arrivarti un annuncio finto,
   formattato come quelli veri (titolo in grassetto e link). Se vedi asterischi e barre rovesciate, la
   formattazione è stata rifiutata: il log del workflow ne dice il motivo.
3. **Run workflow** di nuovo senza spunta: memorizza gli annunci già online e ti manda un riepilogo.
   Da quel momento ricevi solo i nuovi.

Se il commit di `seen_jobs.json` fallisce con errore 403: **Settings → Actions → General → Workflow permissions →
Read and write permissions**.

## Personalizzazione (`config.json`)

- **Subito:** keyword nel titolo, livello o tag. **Riepilogo orario "Da controllare"** (solo se c'è qualcosa):
  livello in `doubtful_levels`, oppure una delle `description_keywords` solo nella descrizione.
- `scartati.csv`: titolo e motivo di ogni annuncio scartato (ultimi 3000), per regolare i filtri.
- `positive_keywords`: ne basta una nel titolo, nel livello o nei tag per la notifica immediata.
- `negative_keywords`: scartano per titolo o livello.
- `excluded_levels`: livelli da scartare. `doubtful_levels`: livelli che finiscono nel riepilogo orario.
- `description_negative_keywords` e `max_years_experience`: scartano dopo aver letto la descrizione.
- Per ricevere solo ruoli junior, togli da `positive_keywords` i termini generici (`3D`, `Unity`, `Unreal`, `VFX`...).
- `excluded_locations`: paesi e città da scartare. Un annuncio passa se almeno una sede non è esclusa;
  quelli senza luogo passano. Con `allow_any_remote: true` il remoto passa sempre (controlla però che
  non sia limitato a un paese). La Svizzera non è esclusa.
- `use_ai_filter: true`: un modello economico (`claude-haiku-5-5`) ricontrolla ogni annuncio. È a pagamento
  (serve una API key Anthropic). Se la chiamata fallisce, l'annuncio viene notificato comunque.
- Altri studi: aggiungi una voce con `"parser": "greenhouse"` o `"ashby"` e il `"board"` che compare nell'URL
  della loro pagina carriere (vale anche per `"lever"` e `"smartrecruiters"`).

## Prova sul PC

```powershell
pip install -r requirements.txt
```
```powershell
python main.py --dry-run --no-seed --only "Work With Indies"
```
```powershell
python -m unittest discover -s tests
```

`--dry-run` stampa a schermo senza inviare nulla; `--no-seed` tratta tutti gli annunci come nuovi.

## Limiti da conoscere

- I controlli ogni 15 minuti partono da cron-job.org (richiede un token GitHub: alla scadenza va rinnovato).
  Il cron di GitHub, non puntuale, resta come riserva al minuto 50 di ogni ora.
- Di ogni sito HTML viene letta la prima pagina (due per InGame Job, che fissa in alto gli annunci a pagamento).
  DevQuest e le API degli studi danno l'elenco completo.
- Il fallback Playwright (`"fetcher": "playwright"`) non è usato da nessun sito e non è mai stato provato.
- DevQuest viene letto al massimo ogni 55 minuti, GrackleHQ ogni 30 (è lento e a volte non risponde).
- Dai server di GitHub un sito potrebbe rifiutare richieste che dal tuo PC funzionano. Dopo
  `health_alert_after_failures` errori di fila ricevi un avviso su Telegram.
- Stipendio, skill ed esperienza vengono ricavati dal testo: controlla sempre l'annuncio.
- Nei repository pubblici GitHub può sospendere i workflow programmati dopo 60 giorni senza attività.
