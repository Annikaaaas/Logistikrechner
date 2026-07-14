# Lokal testen — Schritt für Schritt

Diese Anleitung ist für den Rechner mit **Netzwerkzugriff auf die
Xentral-Instanz** (Annikas Laptop). Nur dort funktioniert der Testlauf —
aus der Cloud-/Web-Session heraus ist die Xentral-Instanz gesperrt.

## 0. Voraussetzungen

- Python 3.10+ installiert (`python3 --version`)
- Zugriff auf die Xentral-Instanz-URL und ein Personal Access Token
  mit Rechten fürs Ticket-Modul

## 1. Projekt lokal holen

Falls noch nicht vorhanden:

```bash
git clone <REPO-URL>
cd Logistikrechner
git checkout claude/xentral-ticket-mcp-z8oqrn
cd xentral_mcp
```

Falls der Ordner schon da ist: nur `git pull` auf dem Branch.

## 2. Abhängigkeiten + Zugangsdaten

```bash
pip install -r requirements.txt
cp .env.example .env
```

Dann `.env` öffnen und ausfüllen (bleibt lokal, wird durch `.gitignore`
nie eingecheckt):

```
XENTRAL_API_URL=https://DEINE-INSTANZ.xentral.biz
XENTRAL_API_TOKEN=DEIN_TOKEN
```

## 3. ZUERST: read-only Prüfung (ungefährlich)

Das beantwortet die zentrale Frage — welche Ticket-Endpunkte gibt es
wirklich? — **ohne irgendetwas zu verändern oder zu verschicken**:

```bash
python verify_setup.py
```

- Findet das Skript einen funktionierenden Listen-Endpunkt, zeigt es die
  ersten offenen Tickets und den passenden `XENTRAL_TICKETS_LIST_PATH`.
  Diesen Wert dann in `.env` eintragen.
- Findet es keinen, öffne die angezeigte API-Doku-URL im Browser und
  suche dort nach „ticket". Die echten Pfade (`.../{ticket_id}` usw.)
  ebenfalls in `.env` eintragen (siehe `.env.example`).

## 4. Der kritische Test: Entwurf ODER Autoversand?

**Das ist der wichtigste Test überhaupt.** Bevor irgendein echter Kundenfall
angefasst wird, an **einem einzigen Test-Ticket** prüfen, ob eine Antwort als
Entwurf liegen bleibt oder sofort rausgeht.

Am besten ein eigenes Test-Ticket anlegen (z.B. eine Mail von deiner eigenen
Adresse an `hello@drvivienkarl.com`), dann in einem lokalen Claude-Chat mit
angebundenem MCP-Server (siehe Schritt 5):

1. `get_ticket("<test-id>")` — Verlauf lesen
2. `create_ticket_draft_reply("<test-id>", "Test-Entwurf, bitte nicht senden")`
3. **In der Xentral-Oberfläche nachsehen:** Liegt die Antwort als Entwurf da,
   oder wurde sie verschickt (Test-Postfach prüfen)?

- Liegt sie als **Entwurf** → perfekt, Anforderung erfüllt. Weiter zu echten
  Tickets, immer mit „Needs approval".
- Wurde sie **verschickt** → STOP. `create_ticket_draft_reply` nicht weiter
  benutzen. Dann brauchen wir einen anderen Weg (z.B. Entwurf über ein anderes
  Feld/Statusfeld, oder Gmail-Entwurf statt Xentral). Sag mir das Ergebnis,
  dann passe ich den Connector an.

## 5. MCP-Server in Claude Desktop einbinden

In die Claude-Desktop-Konfig (`claude_desktop_config.json`) eintragen:

```json
{
  "mcpServers": {
    "xentral-tickets": {
      "command": "python",
      "args": ["-m", "xentral_mcp.server"],
      "cwd": "/ABSOLUTER/PFAD/zu/Logistikrechner",
      "env": {
        "XENTRAL_API_URL": "https://DEINE-INSTANZ.xentral.biz",
        "XENTRAL_API_TOKEN": "DEIN_TOKEN"
      }
    }
  }
}
```

Claude Desktop neu starten. Danach stehen die vier Tools zur Verfügung
(`list_open_tickets`, `get_ticket`, `create_ticket_draft_reply`,
`set_ticket_status`). `create_ticket_draft_reply` immer bestätigen lassen
(nicht auf „immer erlauben" stellen).

## 6. Testlauf über 5 Tickets (erst NACH Schritt 4)

Sobald Schritt 4 bestätigt hat, dass es wirklich Entwürfe sind:

1. `list_open_tickets()` — die offenen Tickets holen
2. Themen aussortieren, die Claude nicht lösen kann (z.B. „Paket nicht
   angekommen") — die markierst du dir zum Nacharbeiten
3. Für 5 bearbeitbare Tickets je: lesen → Antwort **streng nach Vorlage**
   formulieren (Google-Sheet „Vorlage Customer Happiness", Du-/Sie-Form je
   nach Thema) → als Entwurf ablegen → Insights-Tabelle um eine Zeile
   ergänzen (Datum, Name, Bestellnummer, Mail, Kategorie, Info, Hinweis)
4. Du liest die 5 Entwürfe in Xentral gegen und klickst selbst auf „Senden".

Damit Claude Vorlagen und Insights-Tabelle nutzen kann, muss im selben
Desktop-Client auch der Google-Drive-Connector („DVK Google Drive 2")
verbunden sein.
