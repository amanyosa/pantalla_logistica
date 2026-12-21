#!/usr/bin/env python3
"""
tasques.py — tasques de casa: plantilla mensual, trimestrals, puntuals i del mes.

Setmanes del mes: una setmana (dl..dg) es del mes on cau el seu dijous, i
es numera a partir de la primera d'aquell mes. Aixi la del 28/9 al 4/10 es
la 1 d'octubre, i la del 26/10 a l'1/11 la 5a d'octubre. La 5a setmana no
te tasques de plantilla.

Les tasques de cada setmana es creen quan la setmana es l'actual, una sola
vegada: un canvi a la plantilla s'aplica a partir de la setmana vinent. Les
setmanes futures es mostren calculades a partir de la plantilla.

Us:
    python3 tasques.py importa-inicials pantalla.db   # carrega TASQUES_INICIALS (nomes si no hi ha res)
    python3 tasques.py any 2026 pantalla.db   # escriu el resum d'un any en CSV

Nomes biblioteca estandard.
"""

import json
import sys
from datetime import date, datetime, timedelta

import base
import configuracio as conf

MESOS = ["gener", "febrer", "març", "abril", "maig", "juny", "juliol",
         "agost", "setembre", "octubre", "novembre", "desembre"]
MAX_NOM = 80


class ErrorTasques(ValueError):
    pass


# ---------------------------------------------------------------- calendari

def dilluns_de(d):
    return d - timedelta(days=d.weekday())


def setmana_del_mes(dl):
    """(any, mes, numero) de la setmana que comenca el dilluns `dl`."""
    dj = dl + timedelta(days=3)
    return dj.year, dj.month, (dj.day - 1) // 7 + 1


def trimestre_de(d):
    return f"{d.year}-T{(d.month - 1) // 3 + 1}"


def mesos_del_trimestre(periode):
    any_, t = periode.split("-T")
    primer = (int(t) - 1) * 3 + 1
    return int(any_), [primer, primer + 1, primer + 2]


def setmanes_del_trimestre(periode):
    """Dilluns de totes les setmanes que pertanyen als mesos del trimestre."""
    any_, mesos = mesos_del_trimestre(periode)
    dl = dilluns_de(date(any_, mesos[0], 1))
    if (dl + timedelta(days=3)).month != mesos[0]:
        dl += timedelta(days=7)
    llista = []
    while True:
        a, m, _ = setmana_del_mes(dl)
        if a != any_ or m not in mesos:
            return llista
        llista.append(dl)
        dl += timedelta(days=7)


def inici_trimestre(periode):
    any_, mesos = mesos_del_trimestre(periode)
    return date(any_, mesos[0], 1)


def ara_iso():
    return datetime.now().isoformat(timespec="seconds")


# ---------------------------------------------------------------- validacio

def valida_nom(nom):
    nom = (nom or "").strip() if isinstance(nom, str) else ""
    if not nom:
        raise ErrorTasques("cal un nom")
    return nom[:MAX_NOM]


def valida_persona(persona):
    if persona in (None, ""):
        return None
    if persona not in conf.PERSONES:
        raise ErrorTasques("persona no valida")
    return persona


def valida_setmanes(setmanes):
    if not isinstance(setmanes, list) or not all(s in (1, 2, 3, 4) for s in setmanes):
        raise ErrorTasques("setmanes no valides")
    return ",".join(str(s) for s in sorted(set(setmanes)))


def valida_variants(variants):
    if not isinstance(variants, dict):
        raise ErrorTasques("variants no valides")
    netes = {}
    for k, v in variants.items():
        if k not in ("1", "2", "3", "4") or not isinstance(v, str):
            raise ErrorTasques("variants no valides")
        if v.strip():
            netes[k] = v.strip()[:MAX_NOM]
    return json.dumps(netes, ensure_ascii=False)


def valida_mes(mes):
    if mes in (None, ""):
        return None
    if mes not in (1, 2, 3):
        raise ErrorTasques("mes no valid")
    return mes


# ---------------------------------------------------------------- generacio

def genera_setmana(con, dl):
    """Crea les tasques de plantilla de la setmana `dl`, una sola vegada."""
    periode = dl.isoformat()
    generades = base.llegeix_ajust(con, "setmanes_generades", [])
    if periode in generades:
        return
    _, _, n = setmana_del_mes(dl)
    for p in con.execute("SELECT * FROM plantilla ORDER BY ordre, id").fetchall():
        if str(n) not in p["setmanes"].split(","):
            continue
        # Ja hi es (feta, pendent o treta d'aquesta setmana a ma).
        if con.execute("SELECT 1 FROM tasca WHERE plantilla_id = ? AND periode = ?", (p["id"], periode)).fetchone():
            continue
        # N'hi ha una de pendent d'una setmana anterior: es mostra com a endarrerida, no es duplica.
        if con.execute("SELECT 1 FROM tasca WHERE plantilla_id = ? AND periode < ? AND feta IS NULL "
                       "AND esborrada = 0", (p["id"], periode)).fetchone():
            continue
        nom = json.loads(p["variants"]).get(str(n)) or p["nom"]
        con.execute("INSERT INTO tasca (tipus, nom, persona, plantilla_id, periode, creada) "
                    "VALUES ('setmana', ?, ?, ?, ?, ?)", (nom, p["persona"], p["id"], periode, ara_iso()))
    base.desa_ajust(con, "setmanes_generades", (generades + [periode])[-30:])


def genera_trimestre(con, periode):
    """Crea les trimestrals del trimestre que encara no hi siguin."""
    for t in con.execute("SELECT * FROM trimestral").fetchall():
        con.execute("INSERT OR IGNORE INTO tasca (tipus, nom, persona, trimestral_id, periode, creada) "
                    "VALUES ('trimestre', ?, ?, ?, ?, ?)", (t["nom"], t["persona"], t["id"], periode, ara_iso()))


def al_dia(con):
    """Genera el que toqui per avui. Retorna (dilluns, trimestre)."""
    avui = date.today()
    dl, q = dilluns_de(avui), trimestre_de(avui)
    with con:
        genera_setmana(con, dl)
        genera_trimestre(con, q)
    return dl, q


# ---------------------------------------------------------------- lectura

def fitxa(fila, dl_actual=None):
    t = {
        "id": fila["id"],
        "nom": fila["nom"],
        "persona": fila["persona"],
        "feta": bool(fila["feta"]),
    }
    if dl_actual and fila["tipus"] == "setmana" and fila["periode"] < dl_actual.isoformat():
        _, mes, n = setmana_del_mes(date.fromisoformat(fila["periode"]))
        t["endarrerida"] = f"de la setm. {n}" if mes == setmana_del_mes(dl_actual)[1] else f"de la setm. {n} {de(MESOS[mes - 1])}"
    return t


def de(paraula):
    """'de novembre', pero "d'octubre"."""
    return f"d'{paraula}" if paraula[0] in "aeiouàèéíòóú" else f"de {paraula}"


# Ordre de les tasques: el de ORDRE_TASQUES, i les de ningu al final.
ORDRE = ("CASE persona " + " ".join(f"WHEN '{p}' THEN {i}" for i, p in enumerate(conf.ORDRE_TASQUES))
         + f" ELSE {len(conf.ORDRE_TASQUES)} END, id")


def tauleta(cami_db):
    """El que mostra la columna de tasques de la tauleta."""
    con = base.connecta(cami_db)
    try:
        dl, q = al_dia(con)
        any_, mes, n = setmana_del_mes(dl)
        endarrerides = con.execute(
            f"SELECT * FROM tasca WHERE tipus = 'setmana' AND periode < ? AND feta IS NULL AND esborrada = 0 "
            f"ORDER BY periode, {ORDRE}", (dl.isoformat(),)).fetchall()
        setmana = con.execute(
            f"SELECT * FROM tasca WHERE tipus = 'setmana' AND periode = ? AND esborrada = 0 ORDER BY {ORDRE}",
            (dl.isoformat(),)).fetchall()
        trim = con.execute(
            "SELECT tasca.*, trimestral.mes AS mes_trim FROM tasca LEFT JOIN trimestral ON trimestral.id = tasca.trimestral_id "
            "WHERE tipus = 'trimestre' AND periode = ? AND esborrada = 0", (q,)).fetchall()
        puntuals = con.execute(
            f"SELECT * FROM tasca WHERE tipus = 'puntual' AND esborrada = 0 AND (feta IS NULL OR feta >= ?) ORDER BY {ORDRE}",
            (inici_trimestre(q).isoformat(),)).fetchall()
        del_mes = con.execute(
            f"SELECT * FROM tasca WHERE tipus = 'mes' AND periode = ? AND esborrada = 0 ORDER BY {ORDRE}",
            (f"{date.today():%Y-%m}",)).fetchall()
    finally:
        con.close()

    _, mesos = mesos_del_trimestre(q)
    mes_actual = mesos.index(date.today().month) + 1
    # Trimestrals pendents: primer les d'aquest mes o ja passades, despres les sense mes, despres les futures.
    clau = lambda f: (0 if f["mes_trim"] and f["mes_trim"] <= mes_actual else 1 if not f["mes_trim"] else 2,
                      f["mes_trim"] or 0, f["id"])
    pendents_trim = sorted([f for f in trim if not f["feta"]], key=clau)

    def resum(files, mostra):
        fetes = [f for f in files if f["feta"]]
        return {
            "total": len(files),
            "fetes": len(fetes),
            "fetes_per_persona": {p: sum(1 for f in fetes if f["persona"] == p) for p in conf.PERSONES},
            "pendents": [dict(fitxa(f), mes=MESOS[mesos[f["mes_trim"] - 1]] if "mes_trim" in f.keys() and f["mes_trim"] else None)
                         for f in mostra],
        }

    return {
        "titol": f"{MESOS[mes - 1]} · setm. {n}",
        "setmana": [fitxa(f, dl) for f in list(endarrerides) + list(setmana)],
        "trimestre": dict(resum(trim, pendents_trim[:2]), nom=f"{MESOS[mesos[0] - 1][:3]}–{MESOS[mesos[2] - 1][:3]}"),
        "puntuals": resum(puntuals, [f for f in puntuals if not f["feta"]][:2]),
        "mes": resum(del_mes, [f for f in del_mes if not f["feta"]]),
        "persones": conf.PERSONES,
    }


def tauleta_futura(cami_db, setmanes):
    """La setmana d'aqui `setmanes` setmanes (1-4), per avançar-ne tasques des de la tauleta."""
    if setmanes not in (1, 2, 3, 4):
        raise ErrorTasques("setmana no valida")
    con = base.connecta(cami_db)
    try:
        dl_actual, _ = al_dia(con)
        dl = dl_actual + timedelta(days=7 * setmanes)
        plantilla = con.execute("SELECT * FROM plantilla ORDER BY ordre, id").fetchall()
        _, mes, n = setmana_del_mes(dl)
        return {
            "setmanes": setmanes,
            "periode": dl.isoformat(),
            "titol": f"{MESOS[mes - 1]} · setm. {n}" if n <= 4 else f"{MESOS[mes - 1]} · 5a setm.",
            "setmana": tasques_setmana(con, dl, dl_actual, plantilla),
        }
    finally:
        con.close()


def pagina(cami_db):
    """Tot el que necessita la pagina de tasques de l'ordinador."""
    con = base.connecta(cami_db)
    try:
        dl, q = al_dia(con)
        plantilla = [{
            "id": p["id"], "nom": p["nom"], "persona": p["persona"],
            "setmanes": [int(s) for s in p["setmanes"].split(",") if s],
            "variants": json.loads(p["variants"]),
        } for p in con.execute("SELECT * FROM plantilla ORDER BY ordre, id")]

        trimestrals = []
        for t in con.execute(f"SELECT * FROM trimestral ORDER BY mes IS NULL, mes, {ORDRE}"):
            inst = con.execute("SELECT * FROM tasca WHERE trimestral_id = ? AND periode = ?", (t["id"], q)).fetchone()
            trimestrals.append({"id": t["id"], "nom": t["nom"], "persona": t["persona"], "mes": t["mes"],
                                "tasca": fitxa(inst) if inst and not inst["esborrada"] else None})

        puntuals = [fitxa(f) for f in con.execute(
            f"SELECT * FROM tasca WHERE tipus = 'puntual' AND esborrada = 0 AND (feta IS NULL OR feta >= ?) "
            f"ORDER BY feta IS NOT NULL, {ORDRE}", (inici_trimestre(q).isoformat(),))]
        del_mes = [fitxa(f) for f in con.execute(
            f"SELECT * FROM tasca WHERE tipus = 'mes' AND periode = ? AND esborrada = 0 ORDER BY {ORDRE}",
            (f"{date.today():%Y-%m}",))]

        vista = vista_trimestre(con, q, dl)
    finally:
        con.close()

    any_, mesos = mesos_del_trimestre(q)
    return {
        "trimestre": {"periode": q, "mesos": [MESOS[m - 1] for m in mesos]},
        "mes_actual": MESOS[date.today().month - 1],
        "plantilla": plantilla,
        "trimestrals": trimestrals,
        "puntuals": puntuals,
        "mes": del_mes,
        "vista": vista,
        "persones": conf.PERSONES,
    }


def tasques_setmana(con, dl, dl_actual, plantilla):
    """Tasques de la setmana `dl`. Les setmanes futures encara no tenen tasques creades:
    es calcula el que dira la plantilla, menys el que s'hagi tret, mes el que s'hagi afegit."""
    _, _, n = setmana_del_mes(dl)
    periode = dl.isoformat()
    files = con.execute(f"SELECT * FROM tasca WHERE tipus = 'setmana' AND periode = ? ORDER BY {ORDRE}",
                        (periode,)).fetchall()
    if dl <= dl_actual:
        return [fitxa(f) for f in files if not f["esborrada"]]
    per_plantilla = {f["plantilla_id"]: f for f in files if f["plantilla_id"]}
    # Igual que genera_setmana: si n'hi ha una de pendent d'abans, no se'n crearia una altra.
    pendents = {f["plantilla_id"] for f in con.execute(
        "SELECT plantilla_id FROM tasca WHERE plantilla_id IS NOT NULL AND periode < ? AND feta IS NULL AND esborrada = 0",
        (periode,))}
    tasques = []
    if n <= 4:
        for p in plantilla:
            if str(n) not in p["setmanes"].split(","):
                continue
            if p["id"] in pendents and p["id"] not in per_plantilla:
                continue
            f = per_plantilla.get(p["id"])
            if f is None:
                tasques.append({"id": None, "plantilla_id": p["id"], "persona": p["persona"], "feta": False,
                                "nom": json.loads(p["variants"]).get(str(n)) or p["nom"]})
            elif not f["esborrada"]:
                tasques.append(fitxa(f))
    return tasques + [fitxa(f) for f in files if not f["plantilla_id"] and not f["esborrada"]]


def planificar(cami_db, dl):
    """Tasques de la setmana `dl` per a la pagina de Planificar."""
    con = base.connecta(cami_db)
    try:
        dl_actual, _ = al_dia(con)
        plantilla = con.execute("SELECT * FROM plantilla ORDER BY ordre, id").fetchall()
        _, mes, n = setmana_del_mes(dl)
        # Les pendents de setmanes anteriors s'arrosseguen: a la setmana actual o futura
        # tambe surten, perque es vegi tota la feina que hi haura.
        endarrerides = []
        if dl >= dl_actual:
            endarrerides = [fitxa(f, dl) for f in con.execute(
                f"SELECT * FROM tasca WHERE tipus = 'setmana' AND periode < ? AND periode <= ? AND feta IS NULL "
                f"AND esborrada = 0 ORDER BY periode, {ORDRE}", (dl.isoformat(), dl_actual.isoformat()))]
        return {
            "titol": f"{MESOS[mes - 1]} · setm. {n}",
            "estat": "actual" if dl == dl_actual else "passada" if dl < dl_actual else "futura",
            "tasques": endarrerides + tasques_setmana(con, dl, dl_actual, plantilla),
            "persones": conf.PERSONES,
            "balanc": balanc(con, date.today().year),
        }
    finally:
        con.close()


def vista_trimestre(con, q, dl_actual):
    """Totes les setmanes del trimestre, agrupades per mes, com el full en paper."""
    plantilla = con.execute("SELECT * FROM plantilla ORDER BY ordre, id").fetchall()
    mesos = {}
    for dl in setmanes_del_trimestre(q):
        _, mes, n = setmana_del_mes(dl)
        periode = dl.isoformat()
        tasques = tasques_setmana(con, dl, dl_actual, plantilla)
        mesos.setdefault(mes, []).append({
            "dilluns": periode,
            "numero": n,
            "estat": "actual" if dl == dl_actual else "passada" if dl < dl_actual else "futura",
            "tasques": tasques,
        })
    return [{"mes": MESOS[m - 1], "setmanes": s} for m, s in mesos.items()]


# ---------------------------------------------------------------- canvis

# ---------------------------------------------------------------- balanc de l'any

TIPUS = ("setmana", "mes", "trimestre", "puntual")


def balanc(con, any_):
    """Tasques fetes l'any `any_`, per persona: total, per tipus i per mes.
    Compta la persona que la tasca te assignada (qui la fa s'hi posa abans de marcar-la).
    Les que no son de ningu surten a la clau "" ."""
    persones = {k: {"total": 0, "tipus": dict.fromkeys(TIPUS, 0), "mesos": [0] * 12}
                for k in [*conf.PERSONES, ""]}
    for f in con.execute(
            "SELECT persona, tipus, CAST(substr(feta, 6, 2) AS INTEGER) AS mes, COUNT(*) AS n FROM tasca "
            "WHERE feta IS NOT NULL AND esborrada = 0 AND substr(feta, 1, 4) = ? GROUP BY 1, 2, 3",
            (str(any_),)):
        p = persones.get(f["persona"] or "", persones[""])
        p["total"] += f["n"]
        p["tipus"][f["tipus"]] += f["n"]
        p["mesos"][f["mes"] - 1] += f["n"]
    return {"any": any_, "persones": persones}


def csv_any(b):
    """El balanc d'un any en CSV (separat per punt i coma, per al Numbers i l'Excel)."""
    noms = {**{k: p["nom"] for k, p in conf.PERSONES.items()}, "": "Ningú"}
    files = [["Persona", "Total", *[t.capitalize() for t in TIPUS], *[m.capitalize() for m in MESOS]]]
    for k, p in b["persones"].items():
        if k == "" and not p["total"]:
            continue
        files.append([noms[k], p["total"], *[p["tipus"][t] for t in TIPUS], *p["mesos"]])
    return "".join(";".join(str(c) for c in f) + "\n" for f in files)


def desa_anys_passats(cami_db, carpeta=None, copia=None):
    """Desa el CSV de l'any anterior si encara no hi es. Retorna els fitxers desats."""
    import os, shutil
    carpeta = carpeta or conf.ANYS_CARPETA
    copia = conf.ANYS_COPIA if copia is None else copia
    any_ = date.today().year - 1
    nom = f"tasques-{any_}.csv"
    desats = []
    cami = os.path.join(carpeta, nom)
    if not os.path.exists(cami):
        con = base.connecta(cami_db)
        try:
            b = balanc(con, any_)
        finally:
            con.close()
        if not any(p["total"] for p in b["persones"].values()):
            return desats                      # cap tasca feta aquell any
        os.makedirs(carpeta, exist_ok=True)
        with open(cami + ".tmp", "w", encoding="utf-8-sig") as fit:
            fit.write(csv_any(b))
        os.replace(cami + ".tmp", cami)
        desats.append(cami)
    # La copia al disc dur nomes si esta muntat (la carpeta de copies existeix).
    if copia and os.path.isdir(os.path.dirname(copia)) and not os.path.exists(os.path.join(copia, nom)):
        os.makedirs(copia, exist_ok=True)
        shutil.copy2(cami, os.path.join(copia, nom))
        desats.append(os.path.join(copia, nom))
    return desats


def amb_con(cami_db, funcio):
    con = base.connecta(cami_db)
    try:
        with con:
            return funcio(con)
    finally:
        con.close()


def marca(cami_db, cos):
    """Marca o desmarca una tasca. Una de setmana futura es pot fer abans d'hora (vegeu id_tasca)."""
    feta = ara_iso() if cos.get("feta") else None
    def f(con):
        if not con.execute("UPDATE tasca SET feta = ? WHERE id = ? AND esborrada = 0", (feta, id_tasca(con, cos))).rowcount:
            raise ErrorTasques("tasca no trobada")
    amb_con(cami_db, f)


def marca_diverses(cami_db, cos):
    """Marca de cop com a fetes per una persona diverses tasques pendents (des de la tauleta).
    Passen a ser d'aquesta persona, encara que fossin d'una altra o de ningu."""
    ids = cos.get("ids")
    persona = cos.get("persona")
    if not persona or persona not in conf.PERSONES:
        raise ErrorTasques("persona no valida")
    # Cada tasca es un id, o {plantilla_id, periode} si es d'una setmana futura encara no creada.
    if not isinstance(ids, list) or not ids or not all(isinstance(i, (int, dict)) for i in ids):
        raise ErrorTasques("cap tasca triada")
    ara = ara_iso()
    def f(con):
        for i in ids:
            con.execute("UPDATE tasca SET feta = ?, persona = ? WHERE id = ? AND esborrada = 0 AND feta IS NULL",
                        (ara, persona, id_tasca(con, i if isinstance(i, dict) else {"id": i})))
    amb_con(cami_db, f)


def desa_plantilla(cami_db, cos):
    valors = (valida_nom(cos.get("nom")), valida_persona(cos.get("persona")),
              valida_setmanes(cos.get("setmanes", [])), valida_variants(cos.get("variants", {})))
    def f(con):
        if cos.get("id"):
            if not con.execute("UPDATE plantilla SET nom = ?, persona = ?, setmanes = ?, variants = ? WHERE id = ?",
                               valors + (cos["id"],)).rowcount:
                raise ErrorTasques("tasca no trobada")
        else:
            ordre = con.execute("SELECT COALESCE(MAX(ordre), 0) + 1 FROM plantilla").fetchone()[0]
            con.execute("INSERT INTO plantilla (nom, persona, setmanes, variants, ordre) VALUES (?, ?, ?, ?, ?)",
                        valors + (ordre,))
    amb_con(cami_db, f)


def esborra_plantilla(cami_db, cos):
    # Les tasques ja creades es queden (amb el seu historial); nomes deixa de generar-ne.
    amb_con(cami_db, lambda con: con.execute("DELETE FROM plantilla WHERE id = ?", (cos.get("id"),)))


def desa_trimestral(cami_db, cos):
    nom, persona, mes = valida_nom(cos.get("nom")), valida_persona(cos.get("persona")), valida_mes(cos.get("mes"))
    q = trimestre_de(date.today())
    def f(con):
        if cos.get("id"):
            if not con.execute("UPDATE trimestral SET nom = ?, persona = ?, mes = ? WHERE id = ?",
                               (nom, persona, mes, cos["id"])).rowcount:
                raise ErrorTasques("tasca no trobada")
            # La d'aquest trimestre tambe canvia, si encara no s'ha fet.
            con.execute("UPDATE tasca SET nom = ?, persona = ? WHERE trimestral_id = ? AND periode = ? AND feta IS NULL",
                        (nom, persona, cos["id"], q))
        else:
            ordre = con.execute("SELECT COALESCE(MAX(ordre), 0) + 1 FROM trimestral").fetchone()[0]
            con.execute("INSERT INTO trimestral (nom, persona, mes, ordre) VALUES (?, ?, ?, ?)", (nom, persona, mes, ordre))
        genera_trimestre(con, q)
    amb_con(cami_db, f)


def esborra_trimestral(cami_db, cos):
    q = trimestre_de(date.today())
    def f(con):
        con.execute("UPDATE tasca SET esborrada = 1 WHERE trimestral_id = ? AND periode = ? AND feta IS NULL",
                    (cos.get("id"), q))
        con.execute("DELETE FROM trimestral WHERE id = ?", (cos.get("id"),))
    amb_con(cami_db, f)


def afegeix_tasca(cami_db, cos):
    """Tasca solta: puntual, d'aquest mes, o afegida a una setmana concreta."""
    tipus = cos.get("tipus")
    nom, persona = valida_nom(cos.get("nom")), valida_persona(cos.get("persona"))
    if tipus == "puntual":
        periode = None
    elif tipus == "mes":
        periode = f"{date.today():%Y-%m}"
    elif tipus == "setmana":
        try:
            dl = date.fromisoformat(cos.get("periode") or "")
        except ValueError:
            raise ErrorTasques("setmana no valida")
        periode = dilluns_de(dl).isoformat()
    else:
        raise ErrorTasques("tipus no valid")
    amb_con(cami_db, lambda con: con.execute(
        "INSERT INTO tasca (tipus, nom, persona, periode, creada) VALUES (?, ?, ?, ?, ?)",
        (tipus, nom, persona, periode, ara_iso())))


def id_tasca(con, cos):
    """L'id de la tasca de `cos`: o be {id}, o be {plantilla_id, periode} d'una setmana futura
    que potser encara no s'ha creat. Llavors es crea ara, tal com la crearia la plantilla
    (i quan arribi la setmana ja no es tornara a crear)."""
    if cos.get("id"):
        return cos["id"]
    p = con.execute("SELECT * FROM plantilla WHERE id = ?", (cos.get("plantilla_id"),)).fetchone()
    try:
        dl = dilluns_de(date.fromisoformat(cos.get("periode") or ""))
    except (ValueError, TypeError):
        raise ErrorTasques("setmana no valida")
    if not p:
        raise ErrorTasques("tasca no trobada")
    _, _, n = setmana_del_mes(dl)
    nom = json.loads(p["variants"]).get(str(n)) or p["nom"]
    con.execute("INSERT INTO tasca (tipus, nom, persona, plantilla_id, periode, creada) "
                "VALUES ('setmana', ?, ?, ?, ?, ?) "
                "ON CONFLICT (plantilla_id, periode) WHERE plantilla_id IS NOT NULL DO NOTHING",
                (nom, p["persona"], p["id"], dl.isoformat(), ara_iso()))
    return con.execute("SELECT id FROM tasca WHERE plantilla_id = ? AND periode = ?",
                       (p["id"], dl.isoformat())).fetchone()[0]


def canvia_persona(cami_db, cos):
    """Canvia qui fa una tasca concreta, tambe d'una setmana futura (vegeu id_tasca)."""
    persona = valida_persona(cos.get("persona"))
    def f(con):
        if not con.execute("UPDATE tasca SET persona = ? WHERE id = ?", (persona, id_tasca(con, cos))).rowcount:
            raise ErrorTasques("tasca no trobada")
    amb_con(cami_db, f)


def treu_tasca(cami_db, cos):
    """Treu una tasca concreta. Una de plantilla d'una setmana futura queda apuntada
    com a treta, perque no surti quan arribi la setmana."""
    def f(con):
        if cos.get("id"):
            con.execute("UPDATE tasca SET esborrada = 1 WHERE id = ?", (cos["id"],))
            return
        p = con.execute("SELECT * FROM plantilla WHERE id = ?", (cos.get("plantilla_id"),)).fetchone()
        try:
            periode = dilluns_de(date.fromisoformat(cos.get("periode") or "")).isoformat()
        except ValueError:
            raise ErrorTasques("setmana no valida")
        if not p:
            raise ErrorTasques("tasca no trobada")
        con.execute("INSERT INTO tasca (tipus, nom, persona, plantilla_id, periode, esborrada, creada) "
                    "VALUES ('setmana', ?, ?, ?, ?, 1, ?) "
                    "ON CONFLICT (plantilla_id, periode) WHERE plantilla_id IS NOT NULL DO UPDATE SET esborrada = 1",
                    (p["nom"], p["persona"], p["id"], periode, ara_iso()))
    amb_con(cami_db, f)


# ---------------------------------------------------------------- tasques inicials


def importa_inicials(cami_db):
    """Carrega TASQUES_INICIALS de les dades de casa (nomes si encara no hi ha cap tasca)."""
    full = conf.TASQUES_INICIALS
    con = base.connecta(cami_db)
    try:
        if con.execute("SELECT (SELECT COUNT(*) FROM plantilla) + (SELECT COUNT(*) FROM trimestral)").fetchone()[0]:
            sys.exit("Ja hi ha tasques: no s'importa res.")
        with con:
            for i, (nom, persona, setmanes, variants) in enumerate(full["plantilla"], 1):
                con.execute("INSERT INTO plantilla (nom, persona, setmanes, variants, ordre) VALUES (?, ?, ?, ?, ?)",
                            (nom, persona, valida_setmanes(setmanes), valida_variants(variants), i))
            for i, (nom, persona) in enumerate(full["trimestrals"], 1):
                con.execute("INSERT INTO trimestral (nom, persona, ordre) VALUES (?, ?, ?)", (nom, persona, i))
            # Si la pantalla ja s'havia obert, aquesta setmana es tornara a generar amb la plantilla nova.
            con.execute("DELETE FROM ajust WHERE clau = 'setmanes_generades'")
            for nom in full["puntuals"]:
                con.execute("INSERT INTO tasca (tipus, nom, creada) VALUES ('puntual', ?, ?)", (nom, ara_iso()))
        print(f"Importades {len(full['plantilla'])} tasques mensuals, {len(full['trimestrals'])} trimestrals "
              f"i {len(full['puntuals'])} puntuals.")
    finally:
        con.close()


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "any":
        con = base.connecta(sys.argv[3] if len(sys.argv) > 3 else "pantalla.db")
        sys.stdout.write(csv_any(balanc(con, int(sys.argv[2]))))
    elif len(sys.argv) >= 2 and sys.argv[1] == "importa-inicials":
        cami = sys.argv[2] if len(sys.argv) > 2 else "pantalla.db"
        base.migra(cami)
        importa_inicials(cami)
    else:
        print(__doc__)
