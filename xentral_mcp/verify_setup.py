"""Read-only Prüf-/Discovery-Skript für die Xentral Ticket-API.

Zweck: LOKAL (auf einem Rechner mit Netzwerkzugriff auf die Xentral-Instanz)
ausführen, um die zentrale offene Frage zu beantworten:
  1. Welche Ticket-Endpunkte hat DIESE Instanz wirklich?
  2. Kommen offene Tickets zurück, und wie sehen die Felder aus?

WICHTIG: Dieses Skript macht AUSSCHLIESSLICH lesende Aufrufe (GET). Es legt
nichts an, verschickt nichts und ändert keinen Status. Es ist damit ungefährlich
und der richtige erste Schritt, BEVOR create_ticket_draft_reply getestet wird.

Aufruf (lokal):

    cd xentral_mcp
    cp .env.example .env      # XENTRAL_API_URL und XENTRAL_API_TOKEN eintragen
    pip install -r requirements.txt
    python verify_setup.py

Die Werte werden aus den Umgebungsvariablen bzw. aus einer .env-Datei im selben
Ordner gelesen. Es werden KEINE Secrets ausgegeben oder gespeichert.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

try:
    import httpx
except ImportError:
    print("Fehlt: httpx. Bitte zuerst:  pip install -r requirements.txt")
    sys.exit(1)


def load_dotenv_if_present() -> None:
    """Minimaler .env-Loader (ohne Zusatz-Abhängigkeit)."""
    env_path = Path(__file__).with_name(".env")
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


# Kandidaten-Pfade für "offene Tickets auflisten". Die neue API (v3) hat laut
# öffentlichem Spec keine echten Ticket-Endpunkte, deshalb sind hier bewusst
# mehrere Konventionen (neu + legacy) enthalten. Das Skript probiert alle
# durch und meldet, welche antworten.
CANDIDATE_LIST_PATHS = [
    "/api/v1/tickets",
    "/api/tickets",
    "/api/ticket",
    "/api/v1/ticket",
    "/api/support/tickets",
    "/api/helpdesk/tickets",
]

# Pfade, unter denen die interaktive API-Doku der eigenen Instanz liegen kann.
CANDIDATE_DOC_PATHS = [
    "/www/api/docs.html",
    "/api/docs.html",
    "/www/pages/api/docs.html",
]


def make_client() -> httpx.Client:
    base_url = os.getenv("XENTRAL_API_URL")
    token = os.getenv("XENTRAL_API_TOKEN")
    if not base_url or not token:
        print(
            "XENTRAL_API_URL und XENTRAL_API_TOKEN müssen gesetzt sein "
            "(Umgebungsvariable oder .env im Ordner xentral_mcp/)."
        )
        sys.exit(1)
    return httpx.Client(
        base_url=base_url.rstrip("/"),
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        },
        timeout=30.0,
        follow_redirects=True,
    )


def short(text: str, limit: int = 300) -> str:
    text = text.replace("\n", " ").strip()
    return text if len(text) <= limit else text[:limit] + " …"


def probe_list_paths(client: httpx.Client) -> str | None:
    print("\n== 1. Ticket-Listen-Endpunkte suchen (nur GET) ==")
    working: str | None = None
    for path in CANDIDATE_LIST_PATHS:
        try:
            resp = client.get(path, params={"status": "open"})
        except httpx.HTTPError as exc:  # Netzwerk/DNS/TLS
            print(f"  {path:28} -> Fehler: {exc}")
            continue
        code = resp.status_code
        if code == 200:
            print(f"  {path:28} -> 200 OK  ✅")
            if working is None:
                working = path
            preview_tickets(resp)
        elif code in (401, 403):
            print(f"  {path:28} -> {code}  (Auth/Recht fehlt für diesen Pfad)")
        elif code == 404:
            print(f"  {path:28} -> 404  (Pfad existiert nicht)")
        else:
            print(f"  {path:28} -> {code}  {short(resp.text, 120)}")
    return working


def preview_tickets(resp: httpx.Response) -> None:
    try:
        data = resp.json()
    except ValueError:
        print(f"       Antwort ist kein JSON: {short(resp.text, 200)}")
        return
    # Xentral-Antworten kommen mal als Liste, mal unter "data".
    items = data.get("data") if isinstance(data, dict) else data
    if not isinstance(items, list):
        print(f"       JSON, aber keine Liste erkennbar. Struktur: {short(str(data))}")
        return
    print(f"       {len(items)} Einträge gefunden. Felder des ersten Eintrags:")
    if items:
        print(f"       {list(items[0].keys())}")
    for i, item in enumerate(items[:5], 1):
        subj = item.get("subject") or item.get("betreff") or item.get("title") or "?"
        sender = item.get("from") or item.get("absender") or item.get("email") or "?"
        tid = item.get("id") or item.get("ticket_id") or "?"
        print(f"         [{i}] id={tid}  von={sender}  betreff={short(str(subj), 60)}")


def probe_docs(client: httpx.Client) -> None:
    print("\n== 2. API-Doku der Instanz suchen (um Ticket-Pfade zu finden) ==")
    for path in CANDIDATE_DOC_PATHS:
        try:
            resp = client.get(path, headers={"Accept": "text/html"})
        except httpx.HTTPError as exc:
            print(f"  {path:28} -> Fehler: {exc}")
            continue
        if resp.status_code == 200:
            has_ticket = "ticket" in resp.text.lower()
            print(
                f"  {path:28} -> 200 OK ✅  "
                f"(erwähnt 'ticket': {'JA' if has_ticket else 'nein'})"
            )
            print(f"       Im Browser öffnen: {client.base_url}{path}")
        else:
            print(f"  {path:28} -> {resp.status_code}")


def main() -> None:
    load_dotenv_if_present()
    client = make_client()
    print(f"Instanz: {client.base_url}")
    print("Modus:   NUR LESEN (keine Entwürfe, kein Versand, keine Status-Änderung)")

    working = probe_list_paths(client)
    probe_docs(client)

    print("\n== Ergebnis ==")
    if working:
        print(f"Funktionierender Listen-Endpunkt: {working}")
        print("In .env eintragen, z.B.:")
        print(f"  XENTRAL_TICKETS_LIST_PATH={working}")
        print(
            "\nNächster Schritt: EINEN einzelnen Entwurf an einem TEST-Ticket "
            "testen und in der Xentral-Oberfläche prüfen, ob er als Entwurf "
            "liegen bleibt (NICHT verschickt wird), bevor echte Fälle bearbeitet "
            "werden."
        )
    else:
        print(
            "Kein Listen-Endpunkt hat mit 200 geantwortet. Bitte die API-Doku "
            "der Instanz (oben, Punkt 2) im Browser öffnen und dort nach "
            "'ticket' suchen — die echten Pfade dann in .env eintragen."
        )
    client.close()


if __name__ == "__main__":
    main()
