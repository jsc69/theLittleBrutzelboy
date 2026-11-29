# tools/

Python-Hilfsskripte für das Level-System (Platine 1–3). Alle Skripte
operieren auf dem Repo-Root relativ zu ihrer eigenen Datei (`tools/..`) —
es gibt keine hartcodierten Pfade.

## gen_levels.py — Generator

Erzeugt deterministisch (uuid5, feste Namespace-UUID) alle Ressourcen des
Level-Systems und editiert die bestehenden Skripte:

- Neue Custom Events: `initLevel`, `placePartL`, `removePartL`, `drawPartL`
- Neue Szenen `pcb1`/`pcb2`/`pcb3` (Klone der Prototyp-pcb-Szene) samt
  Actor-Klonen, Platz-Triggern, BOM-, Storage-, Löt- und TEST-Trigger
- Level-Auswahl-Szene `levelselect` + Hintergrund
- Storage-Boxen 11–14 und Box-Aktivierung je Level (`BOX_SETS`)
- 16 neue Bauteile (40–55), Hintergründe `pcb1/2/3.png`,
  TO-92-Tiles 356/357 in beiden Tilesets
- Titelszene zeigt auf die Level-Auswahl

Die Prototyp-pcb-Szene (`project/scenes/pcb/**`) bleibt byte-identisch
unverändert.

**Wichtig:** Der Generator ist idempotent, aber nur vom Original-Stand
(vor der Level-Generierung, hier `main` / Commit `6deade2`) aus lauffähig —
seine Edit-Funktionen erwarten die unveränderten Ausgangsdateien und
die geladenen Dateien werden direkt mutiert. Vor jedem Lauf den
Projektstand auf den Basis-Commit zurücksetzen:

```sh
git checkout 6deade2 -- project assets
python3 tools/gen_levels.py
python3 tools/validate.py
git diff HEAD          # leer = Ausgabe byte-identisch zum committeten Stand
git reset              # Index aufräumen (Arbeitskopie bleibt)
```

Der letzte Lauf hat bestätigt: Die Ausgabe ist byte-identisch zum
committeten Stand dieses Branches.

Benötigt: Python 3 + Pillow (`pip install pillow`).

## validate.py — Validator

Prüft den Projektstand nach der Generierung:

- JSON-Parse aller `.gbsres`-Dateien
- Eindeutigkeit der Resource-UUIDs und Node-IDs
- Custom-Event-Referenzen, Variablen- und Symbol-Checks (inkl. Registry)
- PNG-Formate (Größe/Farben der neuen Hintergründe, 4-Farb-Palette)
- Tile-Rendering der neuen TO-92-Tiles (356/357)
- Vorhandensein und Referenz-Integrität der Szenen-Dateien

```sh
python3 tools/validate.py
```

Erwartetes Ergebnis: `0 Fehler, 0 Warnungen`. Benötigt nur die
Python-Standardbibliothek (PNG-Dekodierung inline).

## render_tmx.py — TMX-Vorschau

Rendert eine Tiled-TMX-Karte (inkl. Tileset-Flips) in ein PNG — wurde für
die Entwurfsprüfung der Levelkarten verwendet:

```sh
python3 tools/render_tmx.py pfad/zur/karte.tmx ausgabe.png
```

Benötigt: Pillow. Die Ausgabe enthält alle Layer der Karte.
