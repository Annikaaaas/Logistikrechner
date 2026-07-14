# Xentral Ticket-Connector (MCP-Server)

Ziel: Claude soll offene Xentral-Tickets lesen, eine Antwort formulieren, sie
**nur als Entwurf** im Ticket ablegen (kein Autoversand) und den
Insights-Eintrag automatisch anlegen. Annika liest nur noch und klickt auf
"Senden".

## Status: Grundgerüst steht, zentrale Annahme ist NICHT verifiziert

Bevor `create_ticket_draft_reply` gegen echte Kundentickets läuft, muss
geklärt sein, ob Xentral Entwürfe (kein Autoversand) über die API überhaupt
unterstützt. Das konnte in dieser Session **nicht** gegen die echte Instanz
getestet werden (siehe unten, "Warum nicht verifiziert"). Bis das bestätigt
ist: `create_ticket_draft_reply` nur mit "Needs approval" verwenden und erst
an einem Test-Ticket prüfen, nicht an einem echten Kundenfall.

### Was recherchiert werden konnte (öffentliche Doku)

- **Neue Xentral API (v3, Personal Access Token, `developer.xentral.com`):**
  Im öffentlichen OpenAPI-Spec (`github.com/xentral/api-spec-public`) gibt es
  zwar einen Tag `Ticket` ("Tickets (currently only ticket /queues)"), aber
  **null tatsächliche Endpunkte** dafür im ganzen Spec (207 Pfade insgesamt,
  keiner davon Ticket- oder Queue-bezogen, auch keine Email-Endpunkte). Die
  neue API deckt das Ticket-Modul aktuell also praktisch nicht ab.
- **Legacy API (v1):** Laut Xentral Help Center offiziell "maintenance mode"
  (keine neuen Features, nur kritische Bugfixes) -- und das Ticket-Modul
  selbst ist laut Xentral als Legacy eingestuft. Ob die Legacy-API
  Ticket-Endpunkte hat (lesen, kommentieren, Status setzen, Entwurf statt
  Autoversand), war öffentlich nicht auffindbar. Das lässt sich nur direkt an
  der eigenen Instanz unter `{XENTRAL_API_URL}/www/api/docs.html` prüfen.
- **Von Xentral beworbener MCP-Server:** Konnte nicht offiziell bestätigt
  werden (die Produktseite war für diese Session nicht erreichbar). Gefunden
  wurde stattdessen ein Community-/Drittanbieter-Projekt
  (`github.com/matthiashuebner/xentral-mcp`, nicht offiziell von Xentral),
  das u.a. `search_tickets` und `create_ticket_from_call` auflistet, aber
  keine erkennbare Draft-Funktion für Ticket-Antworten. Nicht als Ersatz für
  einen eigenen Connector geeignet, ohne das Projekt selbst geprüft zu haben.
- Die DVK-eigene bestehende Xentral-Integration (`dvk_influencer_agent`,
  `apotheken_form/apps_script_xentral.gs`) authentifiziert sich erkennbar
  gegen die **Legacy-API** (Muster `XENTRAL_APP_NAME` / `XENTRAL_INIT_KEY`).
  Das ist ein Hinweis darauf, wo am ehesten weitergesucht werden sollte,
  ersetzt aber nicht die Prüfung der Ticket-Endpunkte selbst.

### Warum nicht direkt gegen die eigene Instanz getestet wurde

Diese Claude-Code-Session läuft in einer Cloud-Sandbox mit eingeschränktem
Netzwerkzugriff. Der Host der eigenen Xentral-Instanz war für ausgehende
Verbindungen aus dieser Session gesperrt (Egress-Policy blockiert den Host
mit HTTP 403). Das ist kein Xentral-Problem, sondern eine Einschränkung
dieser Sandbox.

**Nächster konkreter Schritt (das Einzige, was noch fehlt):** Von einem Rechner
mit Zugriff auf die Instanz (z.B. Annikas Laptop, oder eine Claude-Code-Session
mit freigegebenem Netzwerkzugriff auf `*.xentral.biz`) folgendes prüfen:

```bash
curl -H "Authorization: Bearer $XENTRAL_API_TOKEN" \
  "$XENTRAL_API_URL/www/api/docs.html"
```

und in der Doku nach Ticket-Endpunkten suchen (Suche nach "ticket" auf der
Seite). Sobald die echten Pfade bekannt sind, in `.env` eintragen (siehe
`.env.example`) -- der Client in `xentral_client.py` liest sie aus
Umgebungsvariablen, keine Code-Änderung nötig. Am wichtigsten: einen echten
Testaufruf von `create_ticket_draft_reply` an einem Test-Ticket machen und
prüfen, ob die Antwort tatsächlich als Entwurf liegen bleibt oder sofort
verschickt wird.

## Setup

```bash
cd xentral_mcp
pip install -r requirements.txt
cp .env.example .env   # echte Werte eintragen, .env bleibt lokal (siehe .gitignore)
python -m xentral_mcp.server          # stdio, fuer Claude Code / Claude Desktop
python -m xentral_mcp.server --http   # HTTP, fuer Custom Connector in claude.ai
```

Für claude.ai als Custom Connector: den HTTP-Server öffentlich erreichbar
hosten (z.B. Render/Fly.io) und die URL unter Settings -> Connectors ->
Add custom connector eintragen. `create_ticket_draft_reply` sollte in den
Connector-Berechtigungen auf "Ask every time" stehen, nicht auf "Always allow".

## Tools

| Tool | Zweck | Freigabe |
|---|---|---|
| `list_open_tickets(queue?, since?)` | Offene Tickets auflisten | automatisch |
| `get_ticket(ticket_id)` | Volltext + Verlauf lesen | automatisch |
| `create_ticket_draft_reply(ticket_id, body)` | Antwort als Entwurf ablegen | **Needs approval** |
| `set_ticket_status(ticket_id, status)` | Status setzen | automatisch (mutiert, aber ungefährlich) |

## Markenstimme & Insights (Referenz, kein Code)

- Tonalität/Textbausteine: Google-Sheet "Vorlage Customer Happiness"
  (Tabs "Vorlage Antworten auf Fragen", "Vorlage Antworten auf Reklamationen").
- Insights-Tabelle (per "DVK Google Drive 2" Connector erreichbar): Datum,
  Name, Bestellnummer, Mailadresse, Kategorie, Info, Hinweis je bearbeitetem
  Fall. Sobald der Xentral-Anschluss steht, sollte dieser Eintrag automatisch
  nach jeder bearbeiteten Anfrage mit angelegt werden (nicht Teil dieses
  Connectors -- das übernimmt Claude im jeweiligen Chat/Workflow, der diesen
  MCP-Server zusammen mit dem Google-Drive-Connector nutzt).
- Website: drvivienkarl.com, insbesondere `/pages/geld-zuruck-garantie` für
  die 100-Tage-Garantie-Bedingungen.

## Sicherheitshinweis (nicht Teil dieses Connectors, aber wichtig)

Die als Kontext verlinkte Doc mit den API-Keys enthält Klartext-Secrets für
mehrere Systeme (Shopify, Klaviyo, Xentral, Anthropic, Chatarmin, GoAffPro,
Apify) und ist selbst als "NICHT in Git/Cloud/Slack teilen" markiert. Dieser
Connector liest Token ausschließlich aus Umgebungsvariablen und committet
nie Secrets -- es lohnt sich aber, den Zugriff auf dieses Dokument
grundsätzlich zu überprüfen (Rechteumfang, wer Zugriff hat).
