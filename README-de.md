# tz-mcp 📰

mcp-name: io.github.mohammad-abbasi-sh/tz-mcp

Inoffizieller **schreibgeschützter** MCP-Server für **[tz.de](https://www.tz.de)** (tz, die Münchner tz) — die Münchner Boulevardzeitung (Ippen-Gruppe), der Münchner Haushaltsname, verkaufte Auflage 91.464 Exemplare — über die offiziellen RSS-Feeds (kein Schlüssel, kein Login) und Artikelseiten, deren Volltext aus den serverseitig gerenderten `<article>`-Absätzen stammt. Neueste Meldungen, Nachrichten nach Rubrik, Stichwortsuche, Nachrichten nach Autor, das Rubrikenverzeichnis und Artikeltexte. Kein Schlüssel, kein Login.

> Gebaut von Mohammad Abbasi im Rahmen der „Germany MCP factory". Nicht mit tz.de verbunden.

## Für KI-Agenten

In die MCP-Client-Konfiguration eintragen (stdio):

```json
{
  "mcpServers": {
    "tz": {
      "command": "uvx",
      "args": ["tz-mcp==0.1.0"]
    }
  }
}
```

Oder lokal starten: `python -m tz_mcp.server` (benötigt `mcp<2`, `httpx`).

## Tools

| Tool | Beschreibung |
|------|-------------|
| `tz_latest` | Neueste tz.de-Meldungen (der offizielle Haupt-RSS-Feed, 40 Einträge), neueste zuerst — `limit` 1..40. Jeder Eintrag hat Titel, Link zum Artikel, Teaser, Rubrik (aus dem Linkpfad), Autor (dc:creator — bei etwa zwei Dritteln der Einträge leer), Bild-URL (media:thumbnail, 1200x675) und Veröffentlichungszeit |
| `tz_section` | Neueste tz.de-Meldungen aus einer Rubrik (der offizielle Rubriken-RSS-Feed, 40 Einträge — Reise 27) — `section`: `politik`, `sport`, `muenchen`, `bayern`, `deutschland`, `welt`, `wirtschaft`, `stars`, `tv`, `digital`, `gesundheit`, `reise`, `geld`, `meinung`, `verbraucher` oder `auto` („München" wird als Alias für `muenchen` akzeptiert); `limit` 1..40. Wetter ist KEINE Rubrik (der Feed liefert HTTP 200, aber 0 Einträge) |
| `tz_search_news` | tz.de-Meldungen nach Stichwort suchen (Titel + Teaser + Rubrik + Autor) im Haupt-Feed und den sechzehn Rubriken-Feeds — `query` (z. B. „München" oder „Bayern"), `limit` 1..40. Neueste zuerst, nach Link dedupliziert |
| `tz_by_author` | Neueste tz.de-Meldungen eines Autors (das dc:creator-Feld der Feeds) im Haupt- und Rubriken-Feed — `author` (z. B. „Timo Keck", Teilstring, Groß-/Kleinschreibung egal), `limit` 1..40. Etwa zwei Drittel der Feed-Einträge haben keinen Autor und treffen nie |
| `tz_sections` | Die tz.de-Rubriken mit ihren offiziellen RSS-Feed-URLs — politik, sport, muenchen, bayern, deutschland, welt, wirtschaft, stars, tv, digital, gesundheit, reise, geld, meinung, verbraucher, auto |
| `tz_get_article` | Volltext einer tz.de-Artikelseite (die serverseitig gerenderten `<article>`-Absätze) — `url`: eine tz.de-Artikel-URL (/wissen/<slug>-zr-<id>.html). Liefert Titel, Veröffentlichungszeit, Autor ("" bei Agenturmeldungen ohne Byline), Rubrik, Text und Wortzahl. Eine Paywall-Seite liefert, falls sie auftritt, `paywalled: true` mit nur dem Teaser. Feed-URLs, Startseite und externe Links werden abgelehnt |
| `tz_health` | Erreichbarkeitsprüfung (ok / blocked / error) — eine höfliche Anfrage |

Beispielausgabe (`tz_latest`, `limit` 1):

```json
{"feed_title": "tz - tz", "total_results": 40, "count": 1,
 "items": [
  {"title": "30 Prozent weniger Sterberisiko: So einfach lässt sich das laut Studie mit Gehen erreichen",
   "link": "https://www.tz.de/wissen/schritte-pro-tag-wie-gehtempo-und-sterberisiko-zusammenhaengen-zr-94622700.html",
   "description": "Schrittzahl und Gehtempo hängen mit dem Sterberisiko zusammen. Schon kleine Änderungen könnten zählen – entscheidend ist, was dauerhaft passt.",
   "published": "2026-12-04T10:37:49+00:00",
   "section": "wissen", "author": "",
   "image_url": "https://www.tz.de/assets/images/33/171/33171891-kinderloses-paar-beim-spaziergang-2xmMFlbctDef.jpg"},
  ...]}
```

Hinweise:
- Der Server liest die offiziellen **RSS-Feeds** — Haupt-Feed `https://www.tz.de/rssfeed.rdf` (40 Einträge, Kanal-Titel „tz - tz", live geprüft am 2026-12-04) und die sechzehn Rubriken-Feeds `https://www.tz.de/<section>/rssfeed.rdf` (je 40 Einträge — Reise 27: politik, sport, muenchen, bayern, deutschland, welt, wirtschaft, stars, tv, digital, gesundheit, reise, geld, meinung, verbraucher, auto — alle live geprüft am 2026-12-04; die Rubriken-Feeds enthalten eigene Einträge, der Haupt-Feed überschneidet sich mit Politik nur bei 5 von 40 Einträgen).
- **Feed-Einträge haben Autor und Bild, aber keine Kategorie** — die Rubrik wird aus dem Linkpfad abgeleitet (/politik/, /sport/fussball/, …). 13 von 40 Haupt-Feed-Einträgen haben einen `dc:creator`-Autor; alle 40 haben ein `media:thumbnail`-Bild (1200x675). Alle 40 geprüften Feed-Links liegen auf tz.de — keine externen Links gesehen, die Prüfung bleibt trotzdem.
- **Artikeltext, ehrlich:** tz.de-Seiten haben **kein JSON-LD-articleBody** (nur ein WebPage-Block auf beiden geprüften Seiten) — der Text stammt aus den `<article>`-Absätzen. Herausgefiltert werden: die „Von: …" / „Von …"-Byline (als Autor behalten — „Von: Timo Keck" oben auf einer Seite, „Von Gretchen Reynolds." unten auf der anderen), der „KommentareDruckenTeilen…"-JavaScript-Blob des Teilen-Widgets — der bei tz **mit dem ersten `<p>` zusammen mit Bildunterschrift und Lead verschmolzen ist, weshalb der ganze Absatz entfällt** — sowie Werbeabsätze („Ihr Qualitäts-Ticket der washingtonpost.com …", „Unser Newsletter versorgt Sie jeden Abend …"). Der Teaser stammt stattdessen aus der Meta-Description der Seite. Der Kooperationshinweis („Dieser Artikel entstand in Kooperation mit …" / „Dieser Artikel war zuerst … bei der Washingtonpost.com erschienen …") ist echter Artikeltext und bleibt. Ein geprüfter Absatz enthält einen eingebetteten Galerie-Werbefetzen („Fotostrecke ansehen") in sonst echtem Text — er wird gelassen statt chirurgisch entfernt. Geprüft: ein Wissen-Artikel 31 Absätze / 936 Wörter, ein Stars-Artikel 10 Absätze / 362 Wörter.
- **Das Datum kommt aus dem `<time datetime="…Z">`-Tag** (ISO, UTC) — tz-Seiten haben keine „Stand:"-Datumszeile.
- **Paywall (defensiv, ungeprüft):** Weder ein „tz+"-Marker noch ein dataLayer-Flag `isPaywallContent` erschien auf einer der beiden geprüften Seiten; die Feeds haben kein Premium-Kennzeichen — kein Paywall-Artikel konnte geprüft werden. Der Paywall-Zweig (Marker + leerer Text → `paywalled: true` + Teaser) ist implementiert und mit einem synthetischen Fixture getestet; eine Seite ohne verwertbaren Text und ohne Marker wirft einen Fehler, nie eine erfundene Paywall-Behauptung.
- **Wetter ist keine Rubrik:** /wetter/rssfeed.rdf liefert HTTP 200, aber 0 Einträge (live geprüft am 2026-12-04).
- **Keine Videoseiten:** In keinem Feed wurden Videolinks gefunden (alle 40 Haupt-Feed-Links enden auf `.html`) — es gibt keinen Video-Zweig.
- **Namenshinweis:** `tz-mcp` auf PyPI ist frei; der npm-Name `tz-mcp` gehört zu einem unverbundenen, namensgleichen Zeitzonen-Toolkit (`@nopilot/tz-mcp`, latbert), und die offizielle Registry listet `io.github.latbert/tz-mcp` — eine andere Spur, wie die zeit-mcp-npm-Kollision. Dieser Server ist `io.github.mohammad-abbasi-sh/tz-mcp`, nur für tz.de-Nachrichten.
- Daten: die öffentlichen RSS-Feeds und Artikelseiten von tz.de — kein Schlüssel, kein Login, schreibgeschützt.

## Entwicklung

```bash
python3 -m venv .venv && .venv/bin/pip install "mcp<2" httpx pytest
.venv/bin/pip install -e .
.venv/bin/python -m pytest tests/ -q
```

- `tests/test_domain.py` — offline, parst die echten aufgezeichneten Feeds (Haupt 40 Einträge, Politik 40) plus zwei echte Artikelseiten (Wissen, Stars) und ein synthetisches Paywall-Fixture
- `tests/test_live.py` — vorsichtige Live-Anfragen an tz.de

Tests: 33/33 grün (25 offline + 8 live, 2026-12-04).

## Lizenz

[PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/) — kostenlos für persönliche und nicht-kommerzielle Nutzung; kommerzielle Nutzung braucht eine separate Lizenz (siehe LICENSE).

---

Built by [Mohammad Abbasi](https://github.com/mohammad-abbasi-sh) — [Almanibama](https://almanibama.ir) · [mabbasi.ir](https://mabbasi.ir)
