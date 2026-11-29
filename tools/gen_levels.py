#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generator für das Level-System (Platine 1-3) des theLittleBrutzelboy.

Erzeugt deterministisch (uuid5) alle neuen Ressourcen und editiert die
bestehenden Skripte gemäß dem eingefrorenen Design:
 - Neue Custom Events: initLevel, placePartL, removePartL, drawPartL
 - 3 neue Szenen pcb1/pcb2/pcb3 (Klone der pcb-Szene, mit Place-Triggern)
 - Level-Auswahl-Szene levelselect (Korridor-Geometrie)
 - Storage-Boxen 11-14 + Box-Aktivierung je Level
 - 16 neue Bauteile (40-55), PartData->384, Bag->448
 - Title zeigt auf die Level-Auswahl
Die Prototyp-pcb-Szene bleibt byte-identisch unverändert.
"""
import copy
import json
import os
import uuid
import xml.etree.ElementTree as ET
from PIL import Image

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.path.join(REPO, "project")
ASSETS = os.path.join(REPO, "assets")

NS = uuid.UUID("6d1e7a52-93b4-4c8f-a2d1-0b3c5e7f9a61")

# ---------------------------------------------------------------- Konstanten
TS_PCB = "2d13d2f2-db26-49ea-b08c-613b6fcf1688"        # tileset_pcb
TS_LETTERS = "d462cf10-dc1d-417b-83a8-732aec93ae19"    # !letters
PLAYER_SPR = "1fa70697-e172-499a-9327-189df1d9af0e"
SOLDER_SPR = "9a6b1637-5847-4e30-a3d0-6616784f7352"
AVATAR = "e5bfc939-f4ec-41d3-bff5-ca73bde15f14"
EMOTE_BOM = "56423c9c-dca0-4f5b-ad92-28e9660d50f1"
BOX_SPR = "693965e5-ebe9-487f-baac-011fed09650b"

C_LIGHT = (224, 248, 207)
C_LGREEN = (134, 192, 108)
C_DGREEN = (48, 104, 80)
C_DARK = (7, 24, 33)

# Einfrier-Punkte des Designs ----------------------------------------------
V_CURLEVEL = "76"   # currentLevel
V_PADCOUNT = "77"   # padCount
V_PLACECOUNT = "78" # placeCount
V_PLACEPART = "80"  # PlacePartArray  @200
V_PLACEPADS = "81"  # PlacePadsArray  @208
MEM_PARTDATA = 384
MEM_BAG = 448
MEM_PAD = 320
MEM_TILE = 340
MEM_FOOTPRINT = 240
MEM_PLACEPART = 200
MEM_PLACEPADS = 208
EMPTY_PART = 63   # "nicht platziert" in PartFootprint/PlacePartArray (neu)
NO_PAD = 255      # "kein Pad" in PlacePadsArray

PARTS_NEW = [(40, 31425), (41, 31297), (42, 35777), (43, 36417),
             (44, 1419), (45, 1449), (46, 4363), (47, 2155),
             (48, 3049), (49, 651), (50, 971), (51, 2153),
             (52, 10325), (53, 8867), (54, 9635), (55, 3019)]

LEVELS = {
    1: dict(
        pads=[(17, 4, 1), (4, 6, 1), (17, 7, 0), (4, 9, 0), (17, 9, 1),
              (17, 12, 0), (7, 8, 3), (10, 8, 2), (12, 8, 3), (15, 8, 2)],
        places=[(44, 4, 7, 1, [1, 3]), (40, 17, 5, 1, [0, 2]),
                (39, 17, 10, 1, [4, 5]), (45, 8, 8, 0, [6, 7]),
                (54, 13, 8, 0, [8, 9])],
        expected=[44, 40, 39, 45, 54],
        bom=["Stückliste:\nR1 2,2k  R2 220", "D1 1N4007\nD2 LED", "C1 220n"],
        intro=["Eine neue\nPlatine!", "Mal sehen, was\nzu löten ist."]),
    2: dict(
        pads=[(4, 3, 1), (4, 6, 0), (7, 3, 3), (10, 3, 2), (13, 3, 1),
              (13, 6, 0), (4, 8, 3), (7, 8, 2), (10, 8, 1), (10, 11, 0),
              (13, 9, 3), (16, 9, 2), (5, 10, 1), (5, 13, 0)],
        places=[(45, 4, 4, 1, [0, 1]), (54, 8, 3, 0, [2, 3]),
                (41, 13, 4, 1, [4, 5]), (47, 5, 8, 0, [6, 7]),
                (39, 10, 9, 1, [8, 9]), (49, 14, 9, 0, [10, 11]),
                (42, 5, 11, 1, [12, 13])],
        expected=[45, 54, 41, 47, 39, 49, 42],
        bom=["Stückliste:\nR1 220   C1 220n", "D1 1N4148  D2 LED",
             "R2 330k  R3 1k", "Q1 BC547B"],
        intro=["Platine 2!\nMehr Bauteile,", "mehr Lötarbeit.\nAlso los!"]),
    3: dict(
        pads=[(4, 3, 1), (4, 6, 0), (7, 4, 3), (10, 4, 2), (13, 3, 1),
              (13, 6, 0), (5, 8, 1), (5, 11, 0), (8, 8, 3), (11, 8, 2),
              (14, 8, 1), (14, 11, 0), (9, 12, 3), (12, 12, 2)],
        places=[(50, 4, 4, 1, [0, 1]), (53, 8, 4, 0, [2, 3]),
                (40, 13, 4, 1, [4, 5]), (43, 5, 9, 1, [6, 7]),
                (51, 9, 8, 0, [8, 9]), (39, 14, 9, 1, [10, 11]),
                (54, 10, 12, 0, [12, 13])],
        expected=[50, 53, 40, 43, 51, 39, 54],
        bom=["Stückliste:\nR1 1,5k  C1 100n", "D1 1N4007  R2 330",
             "Q1 BC557B  D2 LED", "C2 220n"],
        intro=["Platine 3!\nMit Transistoren\nwird's eng.",
               "Gut Brutzeln!"]),
}
BOX_SETS = {0: set(range(1, 11)), 1: {10, 11, 12, 14},
            2: {10, 11, 12, 13, 14}, 3: {10, 11, 13, 14}}
BOX_POS = {11: (10, 2), 12: (22, 2), 13: (16, 6), 14: (26, 7)}
# Anmerkung: (26,6) ist im Storage-Kollisions-Layout eine Wand -> Box 14 auf (26,7).

# drawPartL Tile-Paare (eingefroren): (tileA, tileB) je Typ/Orientierung
DP_R_H = (140, 141)
DP_R_V = (118, 138)
DP_C = (130, 152)
DP_D_H = (157, 158)
DP_D_V_LED = (117, 137)
DP_D_V = (113, 154)
DP_Q_V = (356, 357)
DP_SIL_H = (219, 198)
DP_SIL_V = (18, 38)

# --------------------------------------------------------------- Helpers
_node_n = [0]


def uid(name):
    return str(uuid.uuid5(NS, name))


def nid():
    _node_n[0] += 1
    return uid("node/%d" % _node_n[0])


def save(path, obj):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)


def load(path):
    with open(path) as f:
        return json.load(f)


def num(v):
    return {"type": "number", "value": v}


def var(v):
    return {"type": "variable", "value": str(v)}


def expr(e):
    return {"type": "expression", "value": e}


# ------------------------------------------------------------- Node-Builder
def comment(text):
    return {"command": "EVENT_COMMENT",
            "args": {"text": text, "__collapse": True}, "id": nid()}


def setv(variable, value, collapse=True):
    return {"command": "EVENT_SET_VALUE",
            "args": {"variable": str(variable), "value": value,
                     "__collapse": collapse}, "id": nid()}


def incv(variable):
    return {"command": "EVENT_INC_VALUE",
            "args": {"variable": str(variable), "__collapse": True},
            "id": nid()}


def call(event_id, collapse=True, **args):
    a = {"customEventId": event_id}
    for k, v in args.items():
        a["$variable[%s]$" % k] = v
    a["__collapse"] = collapse
    return {"command": "EVENT_CALL_CUSTOM_EVENT", "args": a, "id": nid()}


def iff(cond, true=None, false=None, collapse_else=True, disable_else=None):
    args = {"condition": cond, "__collapseElse": collapse_else,
            "__collapse": False}
    if disable_else is not None:
        args["__disableElse"] = disable_else
    return {"command": "EVENT_IF", "args": args,
            "children": {"true": true or [], "false": false or []},
            "id": nid()}


def eq(a, b):
    return {"type": "eq", "valueA": a, "valueB": b}


def ne(a, b):
    return {"type": "ne", "valueA": a, "valueB": b}


def gte(a, b):
    return {"type": "gte", "valueA": a, "valueB": b}


def if_flags(variable, flag, true=None, false=None, collapse=True):
    return {"command": "EVENT_IF_FLAGS_COMPARE",
            "args": {"variable": str(variable), "flag": flag,
                     "__collapseElse": False, "__collapse": collapse},
            "children": {"true": true or [], "false": false or []},
            "id": nid()}


def _flags_node(cmd, variable, bits):
    args = {"variable": str(variable), "__collapse": True}
    for i in range(16):
        args["flag%d" % (i + 1)] = i in bits
    return {"command": cmd, "args": args, "id": nid()}


def add_flags(variable, bits):
    return _flags_node("EVENT_ADD_FLAGS", variable, bits)


def clear_flags(variable, bits):
    return _flags_node("EVENT_CLEAR_FLAGS", variable, bits)


def loop_for(variable, from_, to, body):
    return {"command": "EVENT_LOOP_FOR",
            "args": {"variable": str(variable), "from": num(from_),
                     "comparison": "<=", "to": to, "operation": "+=",
                     "value": num(1), "__collapse": False},
            "children": {"true": body}, "id": nid()}


def switch(variable, cases):
    args = {"variable": str(variable), "choices": len(cases)}
    children = {}
    for i, (value, nodes) in enumerate(cases):
        args["__collapseCase%d" % i] = False
        args["value%d" % i] = num(value)
        children["true%d" % i] = nodes
    args["__collapseElse"] = False
    args["__collapse"] = False
    children["false"] = []
    return {"command": "EVENT_SWITCH", "args": args, "children": children,
            "id": nid()}


def replace_tile(x, y, tile, tileset=TS_PCB):
    return {"command": "EVENT_REPLACE_TILE_XY",
            "args": {"x": x, "y": y, "tilesetId": tileset, "tileIndex": tile,
                     "__collapse": True}, "id": nid()}


def text(lines):
    return {"command": "EVENT_TEXT",
            "args": {"text": lines, "avatarId": AVATAR, "__collapse": False},
            "id": nid()}


def emote(actor_id, emote_id=EMOTE_BOM):
    return {"command": "EVENT_ACTOR_EMOTE",
            "args": {"actorId": actor_id, "emoteId": emote_id,
                     "__collapse": True}, "id": nid()}


def switch_scene(scene_id, x, y, direction):
    return {"command": "EVENT_SWITCH_SCENE",
            "args": {"sceneId": scene_id, "x": num(x), "y": num(y),
                     "direction": direction, "fadeSpeed": "2",
                     "__collapse": True}, "id": nid()}


def actor_cmd(cmd, actor_id):
    return {"command": cmd, "args": {"actorId": actor_id, "__collapse": True},
            "id": nid()}


def gbvm(script_text, refs):
    return {"command": "EVENT_GBVM_SCRIPT",
            "args": {"script": script_text,
                     "references": [{"type": "variable", "id": r}
                                    for r in refs],
                     "__collapse": True},
            "id": nid()}


def arr_write(base_var, base_sym):
    return gbvm("VM_RPN\n.R_REF %s\n.R_REF VAR_ARRAYINDEX\n.R_OPERATOR .ADD\n"
                ".R_STOP\nVM_SET_INDIRECT .ARG0, VAR_ARRAYVALUE\nVM_POP 1"
                % base_sym, [base_var, "37", "38"])


def arr_read(base_var, base_sym):
    return gbvm("VM_RPN\n.R_REF %s\n.R_REF VAR_ARRAYINDEX\n.R_OPERATOR .ADD\n"
                ".R_STOP\nVM_GET_INDIRECT VAR_ARRAYVALUE, .ARG0\nVM_POP 1"
                % base_sym, [base_var, "37", "38"])


def glyph_chain(tiles):
    """Kette aus REPLACE_TILE_XY + INC (Beschriftung im Bag)."""
    nodes = []
    for i, t in enumerate(tiles):
        nodes.append(replace_tile(var("10"), var("11"), num(t),
                                  tileset=TS_LETTERS))
        if i < len(tiles) - 1:
            nodes.append(incv("10"))
    return nodes


def reid(o):
    """Weist allen Knoten in einer kopierten Struktur neue IDs zu."""
    if isinstance(o, dict):
        if "command" in o and "id" in o:
            o["id"] = nid()
        for v in o.values():
            reid(v)
    elif isinstance(o, list):
        for v in o:
            reid(v)
    return o


def remap(o, mapping):
    """Ersetzt UUIDs in Strings und Dict-Keys."""
    if isinstance(o, dict):
        return {mapping.get(k, k) if isinstance(k, str) else k:
                remap(v, mapping) for k, v in o.items()}
    if isinstance(o, list):
        return [remap(v, mapping) for v in o]
    if isinstance(o, str):
        return mapping.get(o, o)
    return o


def remap_prefixes(o, rules):
    """Ersetzt Owner-Praefixe in lokalen Variablen-IDs ('<owner>__Lx')."""
    if isinstance(o, dict):
        return {remap_prefixes(k, rules) if isinstance(k, str) else k:
                remap_prefixes(v, rules) for k, v in o.items()}
    if isinstance(o, list):
        return [remap_prefixes(v, rules) for v in o]
    if isinstance(o, str):
        for p, q in rules:
            if o.startswith(p + "__"):
                return q + o[len(p):]
        return o
    return o


# ------------------------------------------------------- Custom-Event-Index
CE = {}
for fn in os.listdir(os.path.join(PROJ, "scripts")):
    if fn.endswith(".gbsres"):
        d = load(os.path.join(PROJ, "scripts", fn))
        CE[d["name"]] = d["id"]

CE_INITLEVEL = uid("script/initLevel")
CE_PLACEPARTL = uid("script/placePartL")
CE_REMOVEPARTL = uid("script/removePartL")
CE_DRAWPARTL = uid("script/drawPartL")

NEW_LOCALS = []

SCENE_PCB = "b8f3b01f-338c-4a51-9c7a-2321be4dceaf"
SCENE_TITLE = "25297fd8-b51e-4ae6-a782-8687ff31e928"
SCENE_STORAGE = "b7cb7e98-5f86-4bc8-bf9d-4d0559ac6972"
SCENE_LEVELSELECT = uid("scene/levelselect")
SCENE_PCBN = {n: uid("scene/pcb%d" % n) for n in (1, 2, 3)}
BG_PCBN = {n: uid("bg/pcb%d" % n) for n in (1, 2, 3)}
BG_LEVELSELECT = uid("bg/levelselect")

PCB = load(os.path.join(PROJ, "scenes/pcb/scene.gbsres"))
PCB_ACTOR_IDS = {}
for fn in sorted(os.listdir(os.path.join(PROJ, "scenes/pcb/actors"))):
    a = load(os.path.join(PROJ, "scenes/pcb/actors", fn))
    PCB_ACTOR_IDS[a["name"]] = a["id"]

STORAGE_BOX_IDS = {}
for i in range(1, 11):
    a = load(os.path.join(PROJ, "scenes/storage/actors/box%d.gbsres" % i))
    STORAGE_BOX_IDS[i] = a["id"]
NEW_BOX_IDS = {n: uid("actor/storage/box%d" % n) for n in (11, 12, 13, 14)}


# ================================================================ initLevel
def level_case(n):
    lv = LEVELS[n]
    nodes = [setv(V_PADCOUNT, num(len(lv["pads"]))),
             setv(V_PLACECOUNT, num(len(lv["places"])))]
    for i, (x, y, d) in enumerate(lv["pads"]):
        t = (y - 1) * 18 + (x - 1)
        nodes.append(call(CE["setPadDataDirect"], V0=num(i),
                          V1=num(0x8000 | (d << 8) | t)))
        nodes.append(call(CE["setBackgroundTile"], V0=num(i), V1=num(x),
                          V2=num(y), V3=num(d + 40)))
    # Nur die initialisierten Pads neu zeichnen (keine stale Eintraege)
    nodes.append(setv("41", expr("$%s$-1" % V_PADCOUNT)))
    for p, (part_no, x, y, orient, pad_idx) in enumerate(lv["places"]):
        nodes.append(call(CE["setPartFootprintPosition"], V0=num(p),
                          V1=num(x), V2=num(y), V3=num(orient),
                          V4=num(EMPTY_PART)))
        for j, pi in enumerate(pad_idx):
            nodes.append(setv("37", num(p * 2 + j)))
            nodes.append(setv("38", num(pi)))
            nodes.append(arr_write(V_PLACEPADS, "VAR_PLACEPADSARRAY"))
    return nodes


def make_init_level():
    nodes = [
        comment("Level-System: Initialisiert das Level in var76\n"
                "(0 = Prototyp-Platine, 1-3 = Platine 1-3)\n"
                "Array-Basen: PartData=384, Bag=448, Pad=320,\n"
                "Tile=340, PartFootprint=240, PlacePart=200, PlacePads=208"),
        setv("35", num(MEM_PARTDATA)),
        setv("36", num(MEM_BAG)),
        setv("39", num(MEM_PAD)),
        setv("26", num(MEM_FOOTPRINT)),
        setv("40", num(MEM_TILE)),
        setv(V_PLACEPART, num(MEM_PLACEPART)),
        setv(V_PLACEPADS, num(MEM_PLACEPADS)),
        call(CE["initParts"]),
        call(CE["packBags"]),
        switch(V_CURLEVEL, [
            (0, [setv(V_PADCOUNT, num(20)), setv(V_PLACECOUNT, num(7)),
                 call(CE["initPads"]), call(CE["initBackgroundTiles"])]),
            (1, level_case(1)),
            (2, level_case(2)),
            (3, level_case(3)),
        ]),
    ]
    return {"_resourceType": "script", "id": CE_INITLEVEL, "name": "initLevel",
            "symbol": "script_42",
            "description": "Initialisiert das aktuelle Level (var76):\n"
                           "Array-Basen, Bauteile, Bag, Pads, Footprints\n"
                           "und TileArray je Level.",
            "variables": {}, "actors": {}, "script": nodes}


# ================================================================ placePartL
def make_place_part_l():
    pad_body = [
        setv("37", expr("$30$*2+$29$")),
        arr_read(V_PLACEPADS, "VAR_PLACEPADSARRAY"),
        setv("44", var("38")),
        iff(ne(var("38"), num(NO_PAD)), true=[
            call(CE["getPadData"], V0=var("44")),
            add_flags("9", {12}),
            call(CE["setPadDataDirect"], V0=var("44"), V1=var("9")),
            call(CE["drawPad"], V0=var("9")),
        ]),
    ]
    nodes = [
        comment("Platziert Teil <partNo> auf Platz <placeNumber>\n"
                "(Level 1-3: Pads via PlacePadsArray @208)"),
        setv("30", var("V0")),
        call(CE["setPartFootprint"], V0=var("V0"), V1=var("V1")),
        setv("37", var("V0")),
        setv("38", var("V1")),
        arr_write(V_PLACEPART, "VAR_PLACEPARTARRAY"),
        loop_for("29", 0, num(1), pad_body),
        call(CE_DRAWPARTL, V0=var("V0")),
        setv("1", num(255)),
    ]
    return {"_resourceType": "script", "id": CE_PLACEPARTL,
            "name": "placePartL", "symbol": "script_43",
            "description": "Platziert Teil <partNo> auf Platz <placeNumber>\n"
                           "in den Leveln 1-3 (PlacePartArray @200,\n"
                           "PlacePadsArray @208).",
            "variables": {
                "V0": {"id": "V0", "name": "placeNumber",
                       "passByReference": True},
                "V1": {"id": "V1", "name": "partNo",
                       "passByReference": True}},
            "actors": {}, "script": nodes}


# =============================================================== removePartL
def make_remove_part_l():
    pad_body = [
        setv("37", expr("$30$*2+$29$")),
        arr_read(V_PLACEPADS, "VAR_PLACEPADSARRAY"),
        setv("44", var("38")),
        iff(ne(var("38"), num(NO_PAD)), true=[
            call(CE["getPadData"], V0=var("44")),
            clear_flags("9", {12}),
            call(CE["setPadDataDirect"], V0=var("44"), V1=var("9")),
            call(CE["drawPad"], V0=var("9")),
        ]),
    ]
    nodes = [
        comment("Entfernt das Teil von Platz <placeNumber>\n"
                "(Level 1-3): Pads freigeben, Footprint/PlacePart\n"
                "auf 63 (leer), Silhouette neu zeichnen"),
        setv("30", var("V0")),
        call(CE["getPartFootprint"], V0=var("V0")),
        setv("91", expr("($27$ >> 8) & 63")),
        iff(ne(var("91"), num(EMPTY_PART)), true=[loop_for("29", 0, num(1),
                                                           pad_body)]),
        setv("37", var("V0")),
        setv("38", num(EMPTY_PART)),
        arr_write(V_PLACEPART, "VAR_PLACEPARTARRAY"),
        call(CE["setPartFootprint"], V0=var("V0"), V1=num(EMPTY_PART)),
        call(CE_DRAWPARTL, V0=var("V0")),
    ]
    return {"_resourceType": "script", "id": CE_REMOVEPARTL,
            "name": "removePartL", "symbol": "script_44",
            "description": "Entfernt das Teil von Platz <placeNumber>\n"
                           "in den Leveln 1-3.",
            "variables": {
                "V0": {"id": "V0", "name": "placeNumber",
                       "passByReference": True}},
            "actors": {}, "script": nodes}


# ================================================================ drawPartL
def two_tiles(pair, vertical):
    return [replace_tile(var("10"), var("11"), num(pair[0])),
            incv("11" if vertical else "10"),
            replace_tile(var("10"), var("11"), num(pair[1]))]


def make_draw_part_l():
    sil = switch("29", [
        (0, two_tiles(DP_SIL_H, False)),
        (1, two_tiles(DP_SIL_V, True)),
    ])
    r_case = iff(eq(var("31"), num(0)), true=[
        switch("29", [
            (0, two_tiles(DP_R_H, False)),
            (1, two_tiles(DP_R_V, True)),
        ])])
    c_case = iff(eq(var("31"), num(1)), true=two_tiles(DP_C, False))
    d_case = iff(eq(var("31"), num(3)), true=[
        iff(eq(var("29"), num(1)), true=[
            iff(gte(var("90"), num(120)),
                true=two_tiles(DP_D_V_LED, True),
                false=two_tiles(DP_D_V, True)),
        ], false=two_tiles(DP_D_H, False)),
    ])
    q_case = iff(eq(var("31"), num(4)), true=two_tiles(DP_Q_V, True))
    nodes = [
        comment("Zeichnet das Teil an Platz <placeNumber>\n"
                "(Level 1-3): Teil-Tiles nach Typ/Orientierung,\n"
                "bei 63 (leer) die Silhouette"),
        call(CE["getPartFootprint"], V0=var("V0")),
        setv("91", expr("($27$ >> 8) & 63")),
        setv("10", expr("(($27$ & 255) % 18) + 1")),
        setv("11", expr("(($27$ & 255) / 18) + 1")),
        setv("29", expr("($27$ >> 14) & 1")),
        iff(ne(var("91"), num(EMPTY_PART)), true=[
            call(CE["getPartData"], V0=var("91")),
            setv("31", expr("$28$ >> 13")),
            setv("90", expr("($28$ & 8191) >> 6")),
            r_case, c_case, d_case, q_case,
        ], false=[sil]),
    ]
    return {"_resourceType": "script", "id": CE_DRAWPARTL,
            "name": "drawPartL", "symbol": "script_45",
            "description": "Zeichnet das Teil/Silhouette an Platz\n"
                           "<placeNumber> in den Leveln 1-3.",
            "variables": {
                "V0": {"id": "V0", "name": "placeNumber",
                       "passByReference": True}},
            "actors": {}, "script": nodes}


# ============================================================== Edit-Skripte
def edit_initparts():
    path = os.path.join(PROJ, "scripts/initparts.gbsres")
    d = load(path)
    assert d["script"][1]["args"]["variable"] == "35"
    d["script"][1]["args"]["value"] = num(MEM_PARTDATA)
    tmpl = d["script"][45]
    d["script"].append(comment("Neue Bauteile 40-55 (Platine 1-3)"))
    for part_no, data in PARTS_NEW:
        n = copy.deepcopy(tmpl)
        n["id"] = nid()
        n["args"]["$variable[V0]$"] = num(part_no)
        n["args"]["$variable[V1]$"] = num(data)
        d["script"].append(n)
    save(path, d)


def edit_packbags():
    path = os.path.join(PROJ, "scripts/packbags.gbsres")
    d = load(path)
    assert d["script"][0]["args"]["variable"] == "36"
    d["script"][0]["args"]["value"] = num(MEM_BAG)
    for n in d["script"]:
        if n["command"] == "EVENT_LOOP_FOR":
            n["args"]["to"] = num(55)
    save(path, d)


def edit_getpadtosolder():
    path = os.path.join(PROJ, "scripts/getpadtosolder.gbsres")
    d = load(path)
    loop = d["script"][4]
    assert loop["command"] == "EVENT_LOOP_FOR"
    loop["args"]["to"] = expr("$%s$-1" % V_PADCOUNT)
    branch = loop["children"]["true"][1]["children"]["true"]
    if branch[0]["command"] == "EVENT_IF_FLAGS_COMPARE":
        save(path, d)
        return
    assert branch[0]["command"] == "EVENT_SET_VALUE"
    loop["children"]["true"][1]["children"]["true"] = [
        if_flags("9", 14, true=[], false=[branch[0]], collapse=False)]
    save(path, d)


def edit_getpartdata():
    path = os.path.join(PROJ, "scripts/getpartdata.gbsres")
    d = load(path)
    top = d["script"][0]
    if top["command"] == "EVENT_IF" and \
            top["args"].get("condition", {}).get("valueA") == var(V_CURLEVEL):
        return
    script = d["script"]
    assert script[0]["command"] == "EVENT_IF"
    direct = copy.deepcopy(script[0]["children"]["false"])
    d["script"] = [iff(eq(var(V_CURLEVEL), num(0)), true=script,
                       false=direct, collapse_else=False)]
    reid(d["script"])
    save(path, d)


def edit_playeronplace():
    path = os.path.join(PROJ, "scripts/playeronplace.gbsres")
    d = load(path)
    orig = d["script"]
    alt = copy.deepcopy(orig)
    for n in alt:
        stack = [n]
        while stack:
            x = stack.pop()
            if x.get("command") == "EVENT_CALL_CUSTOM_EVENT" and \
                    x["args"]["customEventId"] == CE["placePart"]:
                x["args"]["customEventId"] = CE_PLACEPARTL
            for v in x.get("children", {}).values():
                if isinstance(v, list):
                    stack.extend(v)
    reid(alt)
    d["script"] = [iff(eq(var(V_CURLEVEL), num(0)), true=orig, false=alt,
                       collapse_else=False)]
    reid([d["script"][0]])
    save(path, d)


def edit_writetype():
    path = os.path.join(PROJ, "scripts/writetype.gbsres")
    d = load(path)
    sw = d["script"][7]
    assert sw["command"] == "EVENT_SWITCH"
    sw["args"]["choices"] = 6
    sw["args"]["value5"] = num(4)
    sw["args"]["__collapseCase5"] = False
    sw["children"]["true5"] = [
        replace_tile(var("10"), var("11"), num(26), tileset=TS_LETTERS),
        incv("10"),
        replace_tile(var("10"), var("11"), num(79), tileset=TS_LETTERS),
        incv("10"),
        replace_tile(var("10"), var("11"), num(79), tileset=TS_LETTERS),
    ]
    save(path, d)


def edit_writevalue():
    path = os.path.join(PROJ, "scripts/writevalue.gbsres")
    d = load(path)
    outer = d["script"][2]
    assert outer["command"] == "EVENT_IF_FLAGS_COMPARE"
    # TRUE-Zweig (Typ 4-7): Transistoren BC547B/BC557B ergaenzen
    bc547 = iff(eq(var("V0"), num(35777)),
                true=glyph_chain([11, 12, 5, 4, 7, 11]))
    bc557 = iff(eq(var("V0"), num(36417)),
                true=glyph_chain([11, 12, 5, 5, 7, 11]))
    outer["children"]["true"].append(
        iff(eq(var("31"), num(4)), true=[bc547, bc557]))
    # FALSE-Zweig, Dioden: 1N4007/1N4148 statt Z-Dioden-Kette
    diode = outer["children"]["false"][0]
    assert diode["args"]["condition"] == eq(var("31"), num(3))
    old = diode["children"]["true"]
    inner = iff(eq(var("V0"), num(31297)),
                true=glyph_chain([1, 23, 4, 1, 4, 8]), false=old)
    diode["children"]["true"] = [
        iff(eq(var("V0"), num(31425)),
            true=glyph_chain([1, 23, 4, 0, 0, 7]), false=[inner])]
    save(path, d)


def edit_resetvalues():
    path = os.path.join(PROJ, "scripts/resetvalues.gbsres")
    d = load(path)
    calls = [i for i, n in enumerate(d["script"])
             if n["command"] == "EVENT_CALL_CUSTOM_EVENT" and
             n["args"]["customEventId"] in (
                 CE["initParts"], CE["initPads"], CE["initBackgroundTiles"],
                 CE["packBags"])]
    assert len(calls) == 4
    first = calls[0]
    for i in reversed(calls):
        del d["script"][i]
    d["script"].insert(first, call(CE_INITLEVEL))
    save(path, d)


def edit_title():
    path = os.path.join(PROJ, "scenes/title/scene.gbsres")
    d = load(path)
    count = 0
    stack = list(d["script"])
    while stack:
        n = stack.pop()
        if n.get("command") == "EVENT_SWITCH_SCENE" and \
                n["args"]["sceneId"] == SCENE_PCB:
            n["args"]["sceneId"] = SCENE_LEVELSELECT
            count += 1
        for v in n.get("children", {}).values():
            if isinstance(v, list):
                stack.extend(v)
    assert count == 2
    save(path, d)


# ================================================================== Storage
def edit_storage():
    path = os.path.join(PROJ, "scenes/storage/scene.gbsres")
    d = load(path)
    cases = []
    for lvl in range(4):
        nodes = []
        for b in range(1, 15):
            aid = STORAGE_BOX_IDS.get(b) or NEW_BOX_IDS[b]
            cmd = "EVENT_ACTOR_ACTIVATE" if b in BOX_SETS[lvl] \
                else "EVENT_ACTOR_DEACTIVATE"
            nodes.append(actor_cmd(cmd, aid))
        cases.append((lvl, nodes))
    d["script"].append(switch(V_CURLEVEL, cases))
    save(path, d)

    tpath = os.path.join(PROJ, "scenes/storage/triggers/trigger.gbsres")
    t = load(tpath)
    cases = [(0, [switch_scene(SCENE_PCB, 6, 15, "up")])]
    cases += [(n, [switch_scene(SCENE_PCBN[n], 6, 15, "up")])
              for n in (1, 2, 3)]
    t["script"] = [switch(V_CURLEVEL, cases)]
    save(tpath, t)


def make_storage_boxes():
    tmpl = load(os.path.join(PROJ, "scenes/storage/actors/box1.gbsres"))
    for i, n in enumerate((11, 12, 13, 14)):
        a = copy.deepcopy(tmpl)
        a["id"] = NEW_BOX_IDS[n]
        a["_index"] = 10 + i
        a["symbol"] = "actor_%d" % (26 + i)
        a["name"] = "box%d" % n
        a["x"], a["y"] = BOX_POS[n]
        a["script"] = reid(a["script"])
        a["script"][0]["args"]["variable"] = "2"
        a["script"][0]["args"]["value"] = num(n - 1)
        save(os.path.join(PROJ, "scenes/storage/actors/box%d.gbsres" % n), a)


# ============================================================== Level-Auswahl
def rle_encode(grid, w, h):
    vals = [grid[y][x] for y in range(h) for x in range(w)]
    out = []
    i = 0
    while i < len(vals):
        v = vals[i]
        j = i
        while j < len(vals) and vals[j] == v:
            j += 1
        run = j - i
        out.append("%02x%x%s" % (v, run, "+" if j < len(vals) else "!"))
        i = j
    return "".join(out)


def make_levelselect():
    w, h = 20, 18
    grid = [[0] * w for _ in range(h)]
    for x in range(2, 18):
        grid[3][x] = 15
    collisions = rle_encode(grid, w, h)

    scene = {
        "_resourceType": "scene", "id": SCENE_LEVELSELECT, "_index": 6,
        "type": "TOPDOWN", "name": "levelselect", "symbol": "scene_7",
        "x": 272, "y": 40, "width": w, "height": h,
        "backgroundId": BG_LEVELSELECT, "tilesetId": "",
        "colorModeOverride": "none", "paletteIds": ["default-bg-2", ""],
        "spritePaletteIds": ["default-bg-2"], "autoFadeSpeed": 1,
        "autoFadeEventCollapse": True, "playerSpriteSheetId": PLAYER_SPR,
        "script": [], "playerHit1Script": [], "playerHit2Script": [],
        "playerHit3Script": [], "collisions": collisions,
    }
    sdir = os.path.join(PROJ, "scenes/levelselect")
    os.makedirs(sdir, exist_ok=True)
    save(os.path.join(sdir, "scene.gbsres"), scene)

    rows = [(4, 1), (7, 2), (10, 3), (13, 0), (16, 0)]
    for i, (y, level) in enumerate(rows):
        if level:
            script = [setv(V_CURLEVEL, num(level)), call(CE["resetValues"]),
                      switch_scene(SCENE_PCBN[level], 3, 1, "down")]
        else:
            script = [switch_scene(SCENE_TITLE, 3, 1, "down")]
        t = {"_resourceType": "trigger",
             "id": uid("trigger/levelselect/%d" % i), "_index": i,
             "symbol": "trigger_%d" % (100 + i), "prefabId": "", "name": "",
             "x": 2, "y": y, "width": 16, "height": 1,
             "prefabScriptOverrides": {}, "script": script, "leaveScript": []}
        save(os.path.join(sdir, "triggers", "trigger_%d.gbsres" % i), t)


# ================================================================ pcbN-Szenen
def make_pcb_level(n):
    lv = LEVELS[n]
    scene_id = SCENE_PCBN[n]
    names = ["Flash", "Led", "Magic Smoke", "standingPlayer", "Target"]
    new_actors = {name: uid("actor/pcb%d/%s" % (n, name.lower()))
                  for name in names}
    actor_map = {PCB_ACTOR_IDS[k]: v for k, v in new_actors.items()}
    mapping = {SCENE_PCB: scene_id}
    mapping.update(actor_map)
    scene_rules = [(SCENE_PCB, scene_id)] + list(actor_map.items())
    all_vars = load(os.path.join(PROJ, "variables.gbsres"))["variables"]
    orig_test_id = load(os.path.join(
        PROJ, "scenes/pcb/triggers/trigger_4.gbsres"))["id"]
    test_tid = uid("trigger/pcb%d/test" % n)
    test_rules = [(orig_test_id, test_tid)]

    adir = os.path.join(PROJ, "scenes/pcb%d/actors" % n)
    tdir = os.path.join(PROJ, "scenes/pcb%d/triggers" % n)
    os.makedirs(adir, exist_ok=True)
    os.makedirs(tdir, exist_ok=True)

    pcb_actor_files = {}
    for fn in os.listdir(os.path.join(PROJ, "scenes/pcb/actors")):
        a = load(os.path.join(PROJ, "scenes/pcb/actors", fn))
        pcb_actor_files[a["name"]] = (fn, a)
    for i, name in enumerate(names):
        fn, a = pcb_actor_files[name]
        a = remap(copy.deepcopy(a), mapping)
        a = remap_prefixes(a, [(PCB_ACTOR_IDS[name], new_actors[name])])
        a["id"] = new_actors[name]
        a["symbol"] = "actor_%d" % (30 + (n - 1) * 5 + i)
        reid(a)
        save(os.path.join(adir, fn), a)
        for e in all_vars:
            if e["id"].startswith(PCB_ACTOR_IDS[name] + "__"):
                suffix = e["id"].split("__", 1)[1]
                NEW_LOCALS.append(
                    {"id": "%s__%s" % (new_actors[name], suffix),
                     "name": e["name"],
                     "symbol": "%s_%s_pcb%d" % (
                         e["symbol"], name.lower().replace(" ", ""), n)})

    # ON INIT
    s = PCB["script"]
    on_init = [remap_prefixes(remap(reid(copy.deepcopy(s[0])), mapping),
                              scene_rules)]
    on_init.append(loop_for("L0", 0, expr("$%s$-1" % V_PLACECOUNT),
                            [call(CE_DRAWPARTL, V0=var("L0"))]))
    on_init.append(actor_cmd("EVENT_ACTOR_DEACTIVATE", new_actors["Flash"]))
    on_init.append(actor_cmd("EVENT_ACTOR_DEACTIVATE", new_actors["Led"]))
    on_init.append(remap_prefixes(remap(reid(copy.deepcopy(s[9])), mapping),
                                  scene_rules))
    intro = if_flags("0", 6 + n, true=[],
                     false=[add_flags("0", {6 + n}), text(lv["intro"])])
    on_init.append(intro)
    on_init.append(remap_prefixes(remap(reid(copy.deepcopy(s[11])), mapping),
                                  scene_rules))

    # playerHit1Script: placePart -> removePartL, V1-Arg entfernen
    ph1 = remap_prefixes(remap(copy.deepcopy(PCB["playerHit1Script"]),
                               mapping), scene_rules)
    for n0 in ph1:
        stack = [n0]
        while stack:
            x = stack.pop()
            if x.get("command") == "EVENT_CALL_CUSTOM_EVENT" and \
                    x["args"]["customEventId"] == CE["placePart"]:
                x["args"]["customEventId"] = CE_REMOVEPARTL
                x["args"].pop("$variable[V1]$", None)
            for v in x.get("children", {}).values():
                if isinstance(v, list):
                    stack.extend(v)
    reid(ph1)

    scene = copy.deepcopy(PCB)
    scene["id"] = scene_id
    scene["_index"] = 6 + n
    scene["name"] = "pcb%d" % n
    scene["symbol"] = "scene_%d" % (7 + n)
    scene["x"] = 272
    scene["y"] = 320 + (n - 1) * 170
    scene["backgroundId"] = BG_PCBN[n]
    scene["script"] = on_init
    scene["playerHit1Script"] = ph1
    save(os.path.join(PROJ, "scenes/pcb%d/scene.gbsres" % n), scene)

    for e in all_vars:
        if e["id"].startswith(SCENE_PCB + "__"):
            suffix = e["id"].split("__", 1)[1]
            NEW_LOCALS.append({"id": "%s__%s" % (scene_id, suffix),
                               "name": e["name"],
                               "symbol": "%s_pcb%d" % (e["symbol"], n)})

    # Trigger
    bom = {"_resourceType": "trigger",
           "id": uid("trigger/pcb%d/bom" % n), "_index": 0,
           "symbol": "trigger_%d" % (110 + (n - 1) * 20), "prefabId": "",
           "name": "", "x": 2, "y": 16, "width": 2, "height": 1,
           "prefabScriptOverrides": {},
           "script": [if_flags("34", 0, true=[],
                               false=[emote("$self$"), text(lv["bom"])])],
           "leaveScript": []}
    save(os.path.join(tdir, "trigger.gbsres"), bom)

    for i, (src_fn, tag) in enumerate([("trigger_2", "storage"),
                                       ("trigger_3", "solder"),
                                       ("trigger_5", "empty")]):
        t = remap_prefixes(remap(copy.deepcopy(load(os.path.join(
            PROJ, "scenes/pcb/triggers/%s.gbsres" % src_fn))), mapping),
            scene_rules)
        t["id"] = uid("trigger/pcb%d/%s" % (n, tag))
        t["symbol"] = "trigger_%d" % (110 + (n - 1) * 20 + 1 + i)
        reid(t)
        save(os.path.join(tdir, "%s.gbsres" % src_fn), t)

    # TEST-Trigger
    t = remap_prefixes(remap(copy.deepcopy(load(os.path.join(
        PROJ, "scenes/pcb/triggers/trigger_4.gbsres"))), mapping),
        test_rules)
    t["id"] = test_tid
    t["symbol"] = "trigger_%d" % (110 + (n - 1) * 20 + 4)
    t["script"][4]["args"]["to"] = expr("$%s$-1" % V_PADCOUNT)
    loop7 = t["script"][7]
    assert loop7["command"] == "EVENT_LOOP_FOR"
    loop7["args"]["to"] = expr("$%s$-1" % V_PLACECOUNT)
    sw_node = [c for c in loop7["children"]["true"]
               if c["command"] == "EVENT_SWITCH"][0]
    assert sw_node["args"]["choices"] == 7
    tmpl_if = sw_node["children"]["true0"][0]
    cases = []
    for i, expected in enumerate(lv["expected"]):
        node = copy.deepcopy(tmpl_if)
        node["args"]["condition"]["valueB"] = num(expected)
        node["id"] = nid()
        cases.append((i, [node]))
    loop7["children"]["true"] = [n0 for n0 in loop7["children"]["true"]
                                 if n0["command"] != "EVENT_SWITCH"]
    loop7["children"]["true"].append(switch("L1", cases))
    reid(t["script"])
    save(os.path.join(tdir, "trigger_4.gbsres"), t)
    for e in all_vars:
        if e["id"].startswith(orig_test_id + "__"):
            suffix = e["id"].split("__", 1)[1]
            NEW_LOCALS.append({"id": "%s__%s" % (test_tid, suffix),
                               "name": e["name"],
                               "symbol": "%s_pcb%d" % (e["symbol"], n)})

    # Place-Trigger
    tmpl_t = load(os.path.join(
        PROJ, "scenes/pcb/triggers/trigger_c1.gbsres"))
    c1_id = tmpl_t["id"]
    c1_local = [e for e in all_vars if e["id"] == c1_id + "__L0"]
    c1_name = c1_local[0]["name"] if c1_local else "isPlacing"
    for p, (part_no, x, y, orient, pad_idx) in enumerate(lv["places"]):
        tw, th = (1, 2) if orient == 1 else (2, 1)
        ptid = uid("trigger/pcb%d/place%d" % (n, p))
        t = remap_prefixes(copy.deepcopy(tmpl_t), [(c1_id, ptid)])
        t["id"] = ptid
        t["_index"] = 20 + p
        t["symbol"] = "trigger_%d" % (110 + (n - 1) * 20 + 5 + p)
        t["x"], t["y"], t["width"], t["height"] = x, y, tw, th
        t["script"] = reid(t["script"])
        t["script"][0]["args"]["$variable[V0]$"] = num(p)
        save(os.path.join(tdir, "trigger_p%d.gbsres" % p), t)
        NEW_LOCALS.append({"id": ptid + "__L0", "name": c1_name,
                           "symbol": "var_isplacing_pcb%d_p%d" % (n, p)})


# ================================================================= Variablen
def edit_variables():
    path = os.path.join(PROJ, "variables.gbsres")
    d = load(path)
    lst = d["variables"]
    ids = [e["id"] for e in lst if e["id"].isdigit()]
    assert not {"76", "77", "78", "80", "81"} & set(ids)
    new_globals = [
        {"id": V_CURLEVEL, "name": "currentLevel",
         "symbol": "var_currentlevel"},
        {"id": V_PADCOUNT, "name": "padCount", "symbol": "var_padcount"},
        {"id": V_PLACECOUNT, "name": "placeCount",
         "symbol": "var_placecount"},
        {"id": V_PLACEPART, "name": "PlacePartArray",
         "symbol": "var_placepartarray"},
        {"id": V_PLACEPADS, "name": "PlacePadsArray",
         "symbol": "var_placepadsarray"},
    ]
    # Nach den letzten globalen Variablen (numerische IDs) einfuegen
    last_global = max(i for i, e in enumerate(lst) if e["id"].isdigit())
    for i, e in enumerate(new_globals):
        lst.insert(last_global + 1 + i, e)
    lst.extend(NEW_LOCALS)
    save(path, d)


# ============================================================= Assets (PNGs)
FLIP_H = 0x80000000
FLIP_V = 0x40000000
FLIP_D = 0x20000000


def render_tmx(tmx_path, include_layers):
    root = ET.parse(tmx_path).getroot()
    tsx_dir = os.path.dirname(os.path.abspath(tmx_path))
    ts_list = []
    for ts in root.findall("tileset"):
        firstgid = int(ts.get("firstgid"))
        if ts.get("source"):
            tr = ET.parse(os.path.join(tsx_dir, ts.get("source"))).getroot()
        else:
            tr = ts
        img = tr.find("image")
        img_path = os.path.normpath(os.path.join(tsx_dir, img.get("source")))
        cols = int(tr.get("columns"))
        im = Image.open(img_path).convert("RGBA")
        ts_list.append((firstgid, cols, im))

    def tile_img(gid):
        flip_h = gid & FLIP_H
        flip_v = gid & FLIP_V
        flip_d = gid & FLIP_D
        raw = gid & 0x1FFFFFFF
        for firstgid, cols, im in ts_list:
            n = (im.width // 8) * (im.height // 8)
            if firstgid <= raw < firstgid + n:
                idx = raw - firstgid
                tx = (idx % cols) * 8
                ty = (idx // cols) * 8
                t = im.crop((tx, ty, tx + 8, ty + 8))
                if flip_h:
                    t = t.transpose(Image.FLIP_LEFT_RIGHT)
                if flip_v:
                    t = t.transpose(Image.FLIP_TOP_BOTTOM)
                if flip_d:
                    t = t.transpose(Image.TRANSPOSE)
                if flip_h and flip_v and flip_d:
                    t = t.transpose(Image.FLIP_LEFT_RIGHT)
                return t
        raise RuntimeError("Missing tile gid %d" % raw)

    W = int(root.get("width"))
    H = int(root.get("height"))
    canvas = Image.new("RGBA", (W * 8, H * 8), C_DARK + (255,))
    for layer in root.findall("layer"):
        name = layer.get("name")
        if name not in include_layers:
            continue
        data = layer.find("data").text.strip().replace("\n", "").split(",")
        lw = int(layer.get("width"))
        for i, g in enumerate(data):
            gid = int(g) if g else 0
            if not gid:
                continue
            t = tile_img(gid)
            canvas.alpha_composite(t, ((i % lw) * 8, (i // lw) * 8))
    return canvas


def write_bg_resources():
    tmpl = load(os.path.join(ASSETS, "backgrounds/pcb.png.gbsres"))
    sets = {1: ["Schreibtisch", "Text", "Leiterbahn"],
            2: ["Schreibtisch", "Text", "Leiterbahn"],
            3: ["Schreibtisch", "Text", "Platine"]}
    for n in (1, 2, 3):
        im = render_tmx(os.path.join(ASSETS, "tiles/pcb-level%d.tmx" % n),
                        sets[n])
        im.save(os.path.join(ASSETS, "backgrounds/pcb%d.png" % n))
        res = copy.deepcopy(tmpl)
        res["id"] = BG_PCBN[n]
        res["name"] = "pcb%d" % n
        res["symbol"] = "bg_pcb%d" % n
        res["filename"] = "pcb%d.png" % n
        save(os.path.join(ASSETS, "backgrounds/pcb%d.png.gbsres" % n), res)


def draw_glyph(canvas, glyph, tx, ty, fg):
    letters = Image.open(os.path.join(ASSETS, "tilesets/!letters.png"))
    letters = letters.convert("RGBA")
    sx = (glyph % 20) * 8
    sy = (glyph // 20) * 8
    for yy in range(8):
        for xx in range(8):
            p = letters.getpixel((sx + xx, sy + yy))
            if p[:3] != C_LIGHT:
                canvas.putpixel((tx * 8 + xx, ty * 8 + yy), fg + (255,))


def write_levelselect_bg():
    canvas = Image.new("RGBA", (160, 144), C_DARK + (255,))
    labels = [(1, "AUSWAHL"), (4, "PLATINE 1"), (7, "PLATINE 2"),
              (10, "PLATINE 3"), (13, "ZURUCK"), (16, "ZURUCK")]
    glyph = {"A": 10, "U": 30, "S": 28, "W": 32, "H": 17, "L": 21,
             "P": 25, "T": 29, "I": 18, "N": 23, "E": 14, "Z": 26,
             "R": 27, "C": 12, "K": 20, "1": 1, "2": 2, "3": 3, " ": 79}
    for ty, label in labels:
        glyphs = [glyph[c] for c in label]
        start = (20 - len(glyphs)) // 2
        for i, g in enumerate(glyphs):
            if g != 79:
                draw_glyph(canvas, g, start + i, ty, C_LIGHT)
    canvas.save(os.path.join(ASSETS, "backgrounds/levelselect.png"))
    res = {"_resourceType": "background", "id": BG_LEVELSELECT,
           "name": "levelselect", "symbol": "bg_levelselect",
           "tileColors": "", "filename": "levelselect.png",
           "width": 20, "height": 18, "imageWidth": 160,
           "imageHeight": 144, "autoColor": False}
    save(os.path.join(ASSETS, "backgrounds/levelselect.png.gbsres"), res)


def write_to92_tiles():
    t356 = ["...00...", ".000000."] + ["0......0"] * 6
    t357 = ["0......0"] * 3 + ["00000000"] + ["..0..0.."] * 4
    for fn in ("tilesets/tileset_pcb.png", "tilesets/tileset.png"):
        path = os.path.join(ASSETS, fn)
        im = Image.open(path).convert("RGBA")
        for idx, rows in ((356, t356), (357, t357)):
            tx = (idx % 20) * 8
            ty = (idx // 20) * 8
            for yy in range(8):
                for xx in range(8):
                    c = C_DARK if rows[yy][xx] == "0" else C_LIGHT
                    im.putpixel((tx + xx, ty + yy), c + (255,))
        im.save(path)


# ================================================================ Hauptprogramm
def main():
    write_to92_tiles()
    write_bg_resources()
    write_levelselect_bg()

    save(os.path.join(PROJ, "scripts/initlevel.gbsres"), make_init_level())
    save(os.path.join(PROJ, "scripts/placepartl.gbsres"),
         make_place_part_l())
    save(os.path.join(PROJ, "scripts/removepartl.gbsres"),
         make_remove_part_l())
    save(os.path.join(PROJ, "scripts/drawpartl.gbsres"), make_draw_part_l())

    edit_initparts()
    edit_packbags()
    edit_getpartdata()
    edit_getpadtosolder()
    edit_playeronplace()
    edit_writetype()
    edit_writevalue()
    edit_resetvalues()
    edit_title()
    edit_storage()
    make_storage_boxes()
    make_levelselect()
    for n in (1, 2, 3):
        make_pcb_level(n)
    edit_variables()
    print("OK - Generator abgeschlossen")


if __name__ == "__main__":
    main()
