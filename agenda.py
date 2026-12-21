"""
agenda.py — sincronitzacio de l'agenda d'iCloud i setmana per a la tauleta.

La pantalla mai llegeix iCloud directament: un fil del servidor sincronitza
cada SINCRONITZA_MINUTS i desa una copia a la base. Si iCloud falla, es
continua mostrant l'ultima copia bona i es diu de quan es.
"""

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import base
import configuracio as conf
import icloud
import logistica
import menu

NOMS_DIES = ["Dilluns", "Dimarts", "Dimecres", "Dijous", "Divendres", "Dissabte", "Diumenge"]


def dilluns_de(d):
    return d - timedelta(days=d.weekday())


def assignacio(con):
    """Calendaris que es mostren i de qui son: {nom: clau de PERSONES | "gris"}.

    Es tria a la pagina de configuracio; mentre no s'hagi desat mai,
    val el que diu configuracio.py.
    """
    desada = base.llegeix_ajust(con, "calendaris")
    if desada is not None:
        return desada
    return {nom: persona or "gris" for nom, persona in conf.CALENDARIS.items()}


def persona_de(valor):
    return None if valor == "gris" else valor


def sincronitza(cami_db):
    """Llegeix iCloud i substitueix la copia local. Retorna l'estat desat."""
    zona = ZoneInfo(conf.ZONA)
    inici = datetime.combine(dilluns_de(date.today()), datetime.min.time(), zona)
    fi = inici + timedelta(days=conf.DIES_AGENDA)
    ara = datetime.now(zona).isoformat(timespec="seconds")

    con = base.connecta(cami_db)
    try:
        estat = base.llegeix_ajust(con, "icloud", {})
        estat["darrer_intent"] = ara
        mostrats = set(assignacio(con))
        try:
            # La llista sencera es desa per a la pagina de configuracio.
            disponibles = icloud.llista_calendaris()
            llista = icloud.esdeveniments(inici, fi, noms=mostrats, calendaris=disponibles)
        except icloud.ErrorICloud as e:
            estat["error"] = str(e)
            with con:
                base.desa_ajust(con, "icloud", estat)
            return estat

        with con:
            con.execute("DELETE FROM esdeveniment")
            con.executemany(
                "INSERT INTO esdeveniment (calendari, titol, lloc, inici, fi, tot_el_dia) VALUES (?, ?, ?, ?, ?, ?)",
                [(e["calendari"], e.get("titol") or "(sense títol)", e.get("lloc"),
                  e["inici"].isoformat(), e["fi"].isoformat(), int(e["tot_el_dia"])) for e in llista])
            estat.update({"darrera_bona": ara, "error": None, "quants": len(llista)})
            base.desa_ajust(con, "icloud", estat)
            base.desa_ajust(con, "calendaris_icloud",
                            [{"nom": c["nom"], "color": c["color"]} for c in disponibles])
        return estat
    finally:
        con.close()


def setmana(cami_db, dia):
    """Els 7 dies (dl..dg) de la setmana que conte `dia`, amb l'agenda de cadascun."""
    zona = ZoneInfo(conf.ZONA)
    avui = date.today()
    ara = datetime.now(zona)
    dl = dilluns_de(dia)
    dies = []

    con = base.connecta(cami_db)
    try:
        estat = base.llegeix_ajust(con, "icloud", {})
        quins = assignacio(con)
        apats = menu.apats(con, dl)
        menu_escola = logistica.menu_escola(con)
        with con:
            logistica.genera(con, dl)
        linies = logistica.de_la_setmana(con, dl)
        for n in range(7):
            d = dl + timedelta(days=n)
            seguent = (d + timedelta(days=1)).isoformat()
            # Un esdeveniment surt el dia que comenca; els de tot el dia de
            # diversos dies (p. ex. "cap de setmana fora") surten cada dia.
            files = con.execute(
                "SELECT * FROM esdeveniment WHERE inici < ? AND "
                "(substr(inici, 1, 10) = ? OR (tot_el_dia = 1 AND fi > ?)) "
                "ORDER BY tot_el_dia DESC, inici",
                (seguent, d.isoformat(), d.isoformat())).fetchall()
            esdev = []
            for f in files:
                # Un calendari tret a la configuracio desapareix de seguida,
                # sense esperar la propera sincronitzacio.
                if f["calendari"] not in quins:
                    continue
                fi = datetime.fromisoformat(f["fi"])
                esdev.append({
                    "titol": f["titol"],
                    "lloc": f["lloc"],
                    "hora": None if f["tot_el_dia"] else f["inici"][11:16],
                    "tot_el_dia": bool(f["tot_el_dia"]),
                    "persona": persona_de(quins[f["calendari"]]),
                    "passat": not f["tot_el_dia"] and fi <= ara,
                })
            dies.append({
                "data": d.isoformat(),
                "nom": NOMS_DIES[n],
                "avui": d == avui,
                "passat": d < avui,
                "escola": menu_escola[n] or None,
                "dinar": apats.get(d.isoformat(), {}).get("dinar"),
                "sopar": apats.get(d.isoformat(), {}).get("sopar"),
                "esdeveniments": esdev,
                "logistica": linies.get(d.isoformat(), []),
            })
    finally:
        con.close()

    return {
        "dilluns": dl.isoformat(),
        "setmana": dl.isocalendar().week,
        "dies": dies,
        "persones": conf.PERSONES,
        "escola": conf.ESCOLA["nom"],
        "agenda": {
            "darrera_bona": estat.get("darrera_bona"),
            "error": estat.get("error"),
            # Nomes es llegeix d'iCloud aquesta setmana i les seguents (DIES_AGENDA):
            # d'altres setmanes no hi ha agenda, que no vol dir que no hi hagi res.
            "disponible": dilluns_de(avui) <= dl < dilluns_de(avui) + timedelta(days=conf.DIES_AGENDA),
        },
    }


def calendaris_config(cami_db):
    """Per a la pagina de configuracio: tots els calendaris d'iCloud i com estan assignats."""
    con = base.connecta(cami_db)
    try:
        quins = assignacio(con)
        disponibles = base.llegeix_ajust(con, "calendaris_icloud", [])
        # Un calendari assignat que ja no existeix a iCloud tambe surt, per poder-lo treure.
        noms = {c["nom"] for c in disponibles}
        disponibles += [{"nom": n, "color": None, "desaparegut": True} for n in quins if n not in noms]
        return {
            "calendaris": [dict(c, assignat=quins.get(c["nom"])) for c in disponibles],
            "persones": conf.PERSONES,
        }
    finally:
        con.close()


def desa_calendaris(cami_db, nova):
    """Desa {nom: clau de PERSONES | "gris"}; els calendaris que no hi son no es mostren."""
    valids = set(conf.PERSONES) | {"gris"}
    if not isinstance(nova, dict) or not all(isinstance(n, str) and v in valids for n, v in nova.items()):
        raise ValueError("assignacio de calendaris no valida")
    con = base.connecta(cami_db)
    try:
        with con:
            base.desa_ajust(con, "calendaris", nova)
    finally:
        con.close()
