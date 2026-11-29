import os, json, glob, sys, zlib, struct

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.path.join(ROOT, "project")
errors = []
warns = []


def err(m):
    errors.append(m)
    print("FEHLER:", m)


def warn(m):
    warns.append(m)
    print("WARNUNG:", m)


# ---------------------------------------------------------------- 1. JSON-Parse
gbsres_files = sorted(
    glob.glob(os.path.join(ROOT, "**", "*.gbsres"), recursive=True))
docs = {}
for f in gbsres_files:
    rel = os.path.relpath(f, ROOT)
    try:
        with open(f, "rb") as fh:
            docs[rel] = json.loads(fh.read().decode("utf-8"))
    except Exception as e:
        err("JSON-Parse %s: %s" % (rel, e))
print("gbsres-Dateien geparst:", len(docs))

# ------------------------------------------------------- 2. UUID-Eindeutigkeit
ids = {}
for rel, d in docs.items():
    rid = d.get("id")
    if rid:
        ids.setdefault(rid, []).append(rel)
dups = {k: v for k, v in ids.items() if len(v) > 1}
for k, v in dups.items():
    err("Resource-ID dupliziert %s: %s" % (k, v))

# ------------------------------------------------------- 3. Node-ID-Einmaligkeit
node_ids = {}


def walk_nodes(nodes, where):
    for n in nodes:
        if not isinstance(n, dict):
            continue
        nid = n.get("id")
        if nid:
            node_ids.setdefault(nid, []).append("%s:%s" % (where, n.get("command")))
        for k, v in (n.get("children") or {}).items():
            if isinstance(v, list):
                walk_nodes(v, where)


for rel, d in docs.items():
    if "script" in d and isinstance(d["script"], list):
        walk_nodes(d["script"], rel)
ndups = {k: v for k, v in node_ids.items() if len(v) > 1}
for k, v in ndups.items():
    err("Node-ID dupliziert %s: %s" % (k, v))
print("Node-IDs gesamt:", len(node_ids))

# ------------------------------------------------- 4. Custom-Event-Referenzen
script_ids = set()
for rel, d in docs.items():
    if rel.startswith("project/scripts/"):
        sid = d.get("id")
        if sid:
            script_ids.add(sid)
        nm = os.path.basename(rel)[:-7].lower()
        if sid and sid.lower() != nm:
            pass

known_ce = {}
for rel, d in docs.items():
    if rel.startswith("project/scripts/"):
        nm = os.path.basename(rel)[:-7]
        known_ce[d.get("id", "?")] = nm


def walk_ce(nodes, where):
    for n in nodes:
        if not isinstance(n, dict):
            continue
        if n.get("command") == "EVENT_CALL_CUSTOM_EVENT":
            cid = n["args"].get("customEventId")
            if cid not in known_ce:
                err("Custom-Event-Ref nicht auflösbar %s: %s" % (where, cid))
        for v in (n.get("children") or {}).values():
            if isinstance(v, list):
                walk_ce(v, where)


for rel, d in docs.items():
    if "script" in d and isinstance(d["script"], list):
        walk_ce(d["script"], rel)
print("Custom-Events bekannt:", len(known_ce))

# ------------------------------------------------------- 5. Variablen-Check
vd = docs.get("project/variables.gbsres")
if not vd:
    err("variables.gbsres fehlt")
else:
    entries = vd["variables"]
    seen = {}
    for i, e in enumerate(entries):
        eid = e["id"]
        if eid in seen:
            err("Variablen-ID doppelt: %s (%s / %s)" %
                (eid, seen[eid], e.get("name")))
        seen[eid] = e.get("name")
        if eid.isdigit() and int(eid) > 511:
            err("Variablen-ID > 511: %s %s" % (eid, e.get("name")))
    numeric = [(i, e) for i, e in enumerate(entries) if e["id"].isdigit()]
    print("Numerische Variablen: %d (letzte Position %d, id %s)" %
          (len(numeric), numeric[-1][0], numeric[-1][1]["id"]))
    names = {}
    symbols = {}
    for e in entries:
        nm = e.get("name", "")
        sy = e.get("symbol", "")
        is_local = "__L" in e["id"]
        if nm in names and not is_local:
            err("Globaler Variablen-Name doppelt: %s" % nm)
        names[nm] = e["id"]
        if sy in symbols:
            err("Variablen-Symbol doppelt: %s" % sy)
        symbols[sy] = e["id"]
    for want, nm in [("80", "PlacePartArray"), ("81", "PlacePadsArray"),
                     ("76", "currentLevel"), ("77", "padCount"),
                     ("78", "placeCount")]:
        got = names.get(nm)
        if got != want:
            err("Variable %s erwartet id=%s, gefunden %s" % (nm, want, got))

# --------------------------------------- 6. VAR-Symbol-Konsistenz (GBVM-Skripte)
symmap = {}
for e in vd["variables"]:
    sy = e.get("symbol")
    if sy:
        symmap[sy.lower()] = e["id"]
BUILTIN = {"VAR_ARRAYINDEX", "VAR_ARRAYVALUE"}
import re
for rel in ["project/scripts/initlevel.gbsres",
            "project/scripts/placepartl.gbsres",
            "project/scripts/removepartl.gbsres",
            "project/scripts/drawpartl.gbsres"]:
    with open(os.path.join(ROOT, rel)) as fh:
        txt = fh.read()
    used = set(re.findall(r"VAR_[A-Z0-9_]+", txt))
    for u in sorted(used):
        if u in BUILTIN:
            continue
        vid = symmap.get(("var_" + u[4:]).lower())
        if vid is None:
            err("%s: unbekanntes Symbol %s" % (rel, u))
        else:
            print("%s: %s -> var%s ok" % (os.path.basename(rel), u, vid))

# ------------------------------------------------------------- 7. PNG-Checks
GB = {(224, 248, 207, 255), (134, 192, 108, 255), (48, 104, 80, 255),
      (7, 24, 33, 255), (224, 248, 207), (134, 192, 108), (48, 104, 80),
      (7, 24, 33)}


def read_png(path):
    with open(path, "rb") as fh:
        data = fh.read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    pos, w, h, pal, idat, bitd, ctype = 8, 0, 0, [], b"", 0, 0
    while pos < len(data):
        ln = struct.unpack(">I", data[pos:pos + 4])[0]
        typ = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + ln]
        if typ == b"IHDR":
            w, h, bitd, ctype = struct.unpack(">IIBB", chunk[:10])
        elif typ == b"PLTE":
            pal = [tuple(chunk[i:i + 3]) for i in range(0, ln, 3)]
        elif typ == b"IDAT":
            idat += chunk
        pos += 12 + ln
    raw = zlib.decompress(idat)
    nch = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    stride = w * nch + 1
    out = []
    prev = bytearray(w * nch)
    for y in range(h):
        row = bytearray(raw[y * stride:(y + 1) * stride])
        ft = row[0]
        line = row[1:]
        if ft == 1:
            for i in range(nch, len(line)):
                line[i] = (line[i] + line[i - nch]) & 255
        elif ft == 2:
            for i in range(len(line)):
                line[i] = (line[i] + prev[i]) & 255
        elif ft == 3:
            for i in range(len(line)):
                a = line[i - nch] if i >= nch else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 255
        elif ft == 4:
            for i in range(len(line)):
                a = line[i - nch] if i >= nch else 0
                b = prev[i]
                c = prev[i - nch] if i >= nch else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 255
        out.append(bytes(line))
        prev = line
    px = []
    for y in range(h):
        row = out[y]
        if ctype == 3:
            px.append([pal[row[x]] for x in range(w)])
        elif ctype == 6:
            px.append([tuple(row[x * 4:x * 4 + 4]) for x in range(w)])
        elif ctype == 2:
            px.append([tuple(row[x * 3:x * 3 + 3]) for x in range(w)])
        else:
            err("PNG-Typ %d nicht unterstützt: %s" % (ctype, path))
            return None, None
    return (w, h), px


for name in ["pcb1", "pcb2", "pcb3", "levelselect"]:
    p = os.path.join(ROOT, "assets/backgrounds/%s.png" % name)
    size, px = read_png(p)
    if size is None:
        continue
    if size != (160, 144):
        err("%s.png Größe %s != (160,144)" % (name, size))
    colors = set(c for row in px for c in row)
    bad = {c for c in colors if c not in GB and c[:3] not in
           {(224, 248, 207), (134, 192, 108), (48, 104, 80), (7, 24, 33)}}
    if bad:
        err("%s.png fremde Farben: %s" % (name, list(bad)[:5]))
    print("%s.png: %s, %d Farben" % (name, size, len(colors)))

# ------------------------------------------- 8. Tiles 356/357 in beiden Tilesets
def check_tile(path, idx):
    size, px = read_png(path)
    if size is None:
        return
    w, h = size
    if w != 160:
        err("%s Breite %d != 160" % (path, w))
        return
    cols = w // 8
    tx, ty = (idx % cols) * 8, (idx // cols) * 8
    tile = [px[ty + r][tx:tx + 8] for r in range(8)]
    print(os.path.basename(path), "Tile", idx, "->",
          ["".join("0" if sum(c[:3]) < 380 else "." for c in row)
           for row in tile])


for ts in ["assets/tilesets/tileset_pcb.png", "assets/tilesets/tileset.png"]:
    check_tile(os.path.join(ROOT, ts), 356)
    check_tile(os.path.join(ROOT, ts), 357)

# ------------------------------------------------------- 9. Szenen-/Trigger-Dateien
for n in (1, 2, 3):
    base = "project/scenes/pcb%d" % n
    for sub in ["scene.gbsres"]:
        if not os.path.exists(os.path.join(ROOT, base, sub)):
            err("fehlt: %s/%s" % (base, sub))
    trig = sorted(os.listdir(os.path.join(ROOT, base, "triggers")))
    print("pcb%d triggers:" % n, trig)

# ------------------------------------------------------- 10. Referenz-Integrität
scene_ids = {d["id"]: rel for rel, d in docs.items()
             if rel.endswith("scene.gbsres") and "id" in d}


def walk_scene_refs(nodes, where):
    for n in nodes:
        if not isinstance(n, dict):
            continue
        sid = (n.get("args") or {}).get("sceneId")
        if sid and sid not in scene_ids:
            err("Szenen-Ref nicht auflösbar %s: %s" % (where, sid))
        aid = (n.get("args") or {}).get("actorId")
        if aid and aid.startswith("$") is False and not aid:
            pass
        for v in (n.get("children") or {}).values():
            if isinstance(v, list):
                walk_scene_refs(v, where)


for rel, d in docs.items():
    if "script" in d and isinstance(d["script"], list):
        walk_scene_refs(d["script"], rel)

print()
print("=== ERGEBNIS: %d Fehler, %d Warnungen ===" % (len(errors), len(warns)))
sys.exit(1 if errors else 0)
