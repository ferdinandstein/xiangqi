# Xiangqi – Chinesisches Schach für zwei Spieler

Zwei Personen spielen abwechselnd an einem Gerät. Rot beginnt.

## Starten

Voraussetzung: [uv](https://docs.astral.sh/uv/)

    uv run xiangqi.py

oder direkt `./xiangqi.py`. Die Abhängigkeit (`pygame-ce`) steht als
Skript-Metadaten in `xiangqi.py`; uv installiert sie beim ersten Start
automatisch in seinen eigenen Cache – ein `.venv` im Projektordner ist nicht nötig.

## Bedienung

| Aktion | Maus / Taste |
|---|---|
| Figur wählen und ziehen | Figur anklicken, dann Zielpunkt anklicken |
| Neues Spiel | N |
| Zug zurücknehmen | U oder Backspace |
| Brett drehen | F |
| Brett nach jedem Zug automatisch drehen | A |
| Figuren-Erklärung ein/aus | H |
| Auswahl aufheben | Esc |

Blaue Punkte zeigen erlaubte Züge, rote Ringe mögliche Schlagzüge.
Ein rotes Leuchten um den General zeigt Schach an.

## Figuren

Statt chinesischer Schriftzeichen tragen die Figuren Bildsymbole:

| Symbol | Figur | Zug |
|---|---|---|
| Krone | General | 1 Schritt gerade, nur im Palast |
| Schild | Berater | 1 Schritt diagonal, nur im Palast |
| Elefant | Elefant | 2 Felder diagonal, nicht über den Fluss |
| Pferdekopf | Pferd | 1 gerade + 1 schräg, blockierbar |
| Turm | Wagen | beliebig weit gerade |
| Kanone | Kanone | wie Wagen; schlägt durch Sprung über genau eine Figur |
| Bauer | Soldat | vorwärts, nach dem Fluss auch seitwärts |

Die Erklärung erscheint beim Start und jederzeit mit H.

## Regeln (umgesetzt)

Alle Gangarten inklusive blockiertem Pferdebein, Elefantenauge, Kanonenschirm,
Palast, Fluss und dem Verbot, dass sich die Generäle frei gegenüberstehen.
Wer am Zug ist und keinen legalen Zug mehr hat, verliert (Matt oder Patt).
Die Sonderregeln zu Dauerschach und Wiederholungen werden nicht automatisch geprüft.

Test der Zuggenerierung: `uv run test_rules.py`
