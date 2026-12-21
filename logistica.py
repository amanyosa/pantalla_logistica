"""
logistica.py — setmana base: el que es repeteix cada setmana.

La setmana base te el menu del menjador de l'escola (dl..dv) i la logistica de cada dia
de la setmana (qui porta i recull els nens, extraescolars, cangurs...).

La logistica es copia a cada setmana el primer cop que s'obre (a Planificar o
a la tauleta). A partir d'aqui, la copia d'una setmana es pot retocar sense
tocar la base, i canviar la base no toca les setmanes ja obertes.
"""

import re
from datetime import date, datetime, timedelta

import base
import configuracio as conf

MAX_TEXT = 80
HORA = re.compile(r"^(\d{1,2})(?:[:.h](\d{2})?)?h?$")


class ErrorLogistica(ValueError):
    pass


def dilluns_de(d):
    return d - timedelta(days=d.weekday())


# ---------------------------------------------------------------- validacio

def valida_hora(hora):
    """'8:30', '8.30', '17h', '17' -> 'HH:MM'; buit -> None."""
    if hora is None or (isinstance(hora, str) and not hora.strip()):
        return None
    m = HORA.match(hora.strip().lower()) if isinstance(hora, str) else None
    if not m:
        raise ErrorLogistica("hora no valida (p. ex. 16:30)")
    h, mi = int(m.group(1)), int(m.group(2) or 0)
    if h > 23 or mi > 59:
        raise ErrorLogistica("hora no valida (p. ex. 16:30)")
    return f"{h:02d}:{mi:02d}"


def valida_text(text):
    text = text.strip()[:MAX_TEXT] if isinstance(text, str) else ""
    if not text:
        raise ErrorLogistica("cal escriure que es")
    return text


def valida_persona(persona):
    if persona in (None, ""):
        return None
    if persona not in conf.PERSONES:
        raise ErrorLogistica("persona no valida")
    return persona


def valida_dia(dia):
    if not isinstance(dia, int) or not 0 <= dia <= 6:
        raise ErrorLogistica("dia no valid")
    return dia


def valida_data(data):
    try:
        return date.fromisoformat(data or "")
    except (TypeError, ValueError):
        raise ErrorLogistica("data no valida")


def valida_id(valor):
    if not isinstance(valor, int):
        raise ErrorLogistica("falta l'id")
    return valor


# ---------------------------------------------------------------- lectura

ORDRE = "ORDER BY hora IS NOT NULL, hora, id"


def linia(f):
    return {"id": f["id"], "hora": f["hora"], "text": f["text"], "persona": f["persona"]}


def menu_escola(con):
    """Menu del menjador de l'escola de dl..dg (7 textos, buit si no n'hi ha)."""
    desat = base.llegeix_ajust(con, "menu_escola")
    llista = desat if desat is not None else conf.ESCOLA["menu"]
    return (list(llista) + [""] * 7)[:7]


def setmana_base(cami_db):
    con = base.connecta(cami_db)
    try:
        dies = [[] for _ in range(7)]
        for f in con.execute(f"SELECT * FROM logistica_base {ORDRE}"):
            dies[f["dia"]].append(linia(f))
        return {"escola": conf.ESCOLA["nom"], "menu_escola": menu_escola(con), "dies": dies, "persones": conf.PERSONES}
    finally:
        con.close()


def genera(con, dl):
    """Copia la setmana base a la setmana del dilluns `dl`, una sola vegada.

    Les setmanes passades no s'omplen. Mentre la base sigui buida, la setmana
    no es dona per copiada: aixi, quan s'ompli la base, encara li arribara.
    """
    if dl < dilluns_de(date.today()):
        return
    if con.execute("SELECT 1 FROM logistica_setmana WHERE dilluns = ?", (dl.isoformat(),)).fetchone():
        return
    files = con.execute("SELECT * FROM logistica_base").fetchall()
    if not files:
        return
    con.executemany(
        "INSERT INTO logistica (data, hora, text, persona, base_id) VALUES (?, ?, ?, ?, ?)",
        [((dl + timedelta(days=f["dia"])).isoformat(), f["hora"], f["text"], f["persona"], f["id"]) for f in files])
    con.execute("INSERT INTO logistica_setmana (dilluns) VALUES (?)", (dl.isoformat(),))


def de_la_setmana(con, dl):
    """{'AAAA-MM-DD': [linies]} dels 7 dies, amb les tretes (la tauleta no les mostra)."""
    ara = datetime.now()
    avui, hora_ara = ara.date().isoformat(), ara.strftime("%H:%M")
    fi = (dl + timedelta(days=7)).isoformat()
    resultat = {}
    for f in con.execute(f"SELECT * FROM logistica WHERE data >= ? AND data < ? {ORDRE}", (dl.isoformat(), fi)):
        l = linia(f)
        l["base"] = f["base_id"] is not None
        l["treta"] = bool(f["treta"])
        l["passat"] = f["data"] < avui or (f["data"] == avui and f["hora"] is not None and f["hora"] <= hora_ara)
        resultat.setdefault(f["data"], []).append(l)
    return resultat


# ---------------------------------------------------------------- escriptura

def amb_con(cami_db, funcio):
    con = base.connecta(cami_db)
    try:
        with con:
            return funcio(con)
    finally:
        con.close()


def desa_menu_escola(cami_db, cos):
    dia = valida_dia(cos.get("dia"))
    text = cos.get("text")
    text = text.strip()[:MAX_TEXT] if isinstance(text, str) else ""

    def f(con):
        llista = menu_escola(con)
        llista[dia] = text
        base.desa_ajust(con, "menu_escola", llista)
    amb_con(cami_db, f)
    return {"ok": True}


def desa_linia_base(cami_db, cos):
    """Crea (sense id) o canvia una linia de la setmana base. Retorna {id, hora}."""
    hora, text, persona = valida_hora(cos.get("hora")), valida_text(cos.get("text")), valida_persona(cos.get("persona"))

    def f(con):
        if cos.get("id") is None:
            dia = valida_dia(cos.get("dia"))
            return con.execute("INSERT INTO logistica_base (dia, hora, text, persona) VALUES (?, ?, ?, ?)",
                               (dia, hora, text, persona)).lastrowid
        id_ = valida_id(cos.get("id"))
        if not con.execute("UPDATE logistica_base SET hora = ?, text = ?, persona = ? WHERE id = ?",
                           (hora, text, persona, id_)).rowcount:
            raise ErrorLogistica("aquesta linia ja no hi es")
        return id_
    return {"id": amb_con(cami_db, f), "hora": hora}


def esborra_linia_base(cami_db, cos):
    id_ = valida_id(cos.get("id"))
    amb_con(cami_db, lambda con: con.execute("DELETE FROM logistica_base WHERE id = ?", (id_,)))
    return {"ok": True}


def desa_linia(cami_db, cos):
    """Crea (sense id, amb data) o canvia una linia d'una setmana concreta. Retorna {id, hora}."""
    hora, text, persona = valida_hora(cos.get("hora")), valida_text(cos.get("text")), valida_persona(cos.get("persona"))

    def f(con):
        if cos.get("id") is None:
            data = valida_data(cos.get("data")).isoformat()
            return con.execute("INSERT INTO logistica (data, hora, text, persona) VALUES (?, ?, ?, ?)",
                               (data, hora, text, persona)).lastrowid
        id_ = valida_id(cos.get("id"))
        if not con.execute("UPDATE logistica SET hora = ?, text = ?, persona = ? WHERE id = ?",
                           (hora, text, persona, id_)).rowcount:
            raise ErrorLogistica("aquesta linia ja no hi es")
        return id_
    return {"id": amb_con(cami_db, f), "hora": hora}


def treu_linia(cami_db, cos):
    """Una linia que ve de la base queda treta (es pot recuperar); una d'afegida s'esborra."""
    id_ = valida_id(cos.get("id"))

    def f(con):
        con.execute("DELETE FROM logistica WHERE id = ? AND base_id IS NULL AND treta = 0", (id_,))
        con.execute("UPDATE logistica SET treta = 1 WHERE id = ?", (id_,))
    amb_con(cami_db, f)
    return {"ok": True}


def recupera_linia(cami_db, cos):
    id_ = valida_id(cos.get("id"))
    amb_con(cami_db, lambda con: con.execute("UPDATE logistica SET treta = 0 WHERE id = ?", (id_,)))
    return {"ok": True}


def torna_a_copiar(cami_db, cos):
    """Esborra la logistica d'una setmana (amb els retocs) i hi torna a copiar la base."""
    dl = dilluns_de(valida_data(cos.get("dilluns")))
    if dl < dilluns_de(date.today()):
        raise ErrorLogistica("una setmana passada no es torna a copiar")

    def f(con):
        con.execute("DELETE FROM logistica WHERE data >= ? AND data < ?",
                    (dl.isoformat(), (dl + timedelta(days=7)).isoformat()))
        con.execute("DELETE FROM logistica_setmana WHERE dilluns = ?", (dl.isoformat(),))
        genera(con, dl)
    amb_con(cami_db, f)
    return {"ok": True}
