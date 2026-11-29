# theLittleBrutzlerBoy

## Level-System

Neben der Prototyp-Platine gibt es jetzt drei neue Level (Platine 1–3) mit insgesamt 16 neuen Bauteilen (Nummern 40–55: Dioden 1N4007/1N4148, Transistoren BC547B/BC557B, Widerstände und Kondensatoren). Der Ablauf: Titelbildschirm → Level-Auswahl (Szene `levelselect`) → jeweiliges Level. In der Lager-Szene gibt es vier zusätzliche Storage-Boxen (11–14) für die neuen Bauteile.

Die Level teilen sich die Skripte des Prototyps über die neuen Custom Events `initLevel`, `placePartL`, `removePartL` und `drawPartL`; die Array-Grundlagen für `PartData` und `Bag` wurden dafür verschoben (384 bzw. 448). Das Bauteil mit der Nummer 48 (R 470) nutzt im Prototyp eine Sonderbehandlung als „leer“-Marker — in den neuen Leveln wird stattdessen 63 verwendet, und der 48-Sonderfall gilt nur noch auf der Prototyp-Platine.

Hinweis: Die Bauteil-Zuordnung in Platine 2 und 3 folgt dem eingefrorenen Level-Design (TMX-Karten) und weicht damit vom alten Plan in der ursprünglichen `variables.txt` ab; die Dokumentation wurde auf die Umsetzung aktualisiert.
