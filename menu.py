"""
menu.py — dinar i sopar de cada dia.

De moment es text lliure; a la fase 4 un apat podra anar lligat a una recepta.
"""

from datetime import date, timedelta

import base

QUINS = ("dinar", "sopar")
MAX_TEXT = 120


class ErrorMenu(ValueError):
    pass


def apats(con, dl):
    """{'AAAA-MM-DD': {'dinar': text, 'sopar': text}} dels 7 dies que comencen el dilluns `dl`."""
    fi = (dl + timedelta(days=7)).isoformat()
    resultat = {}
    for f in con.execute("SELECT * FROM apat WHERE data >= ? AND data < ?", (dl.isoformat(), fi)):
        resultat.setdefault(f["data"], {})[f["quin"]] = f["text"]
    return resultat


def desa_apat(cami_db, cos):
    """Desa un apat; un text buit l'esborra."""
    try:
        dia = date.fromisoformat(cos.get("data") or "").isoformat()
    except ValueError:
        raise ErrorMenu("data no valida")
    quin = cos.get("quin")
    if quin not in QUINS:
        raise ErrorMenu("cal dir si es dinar o sopar")
    text = cos.get("text")
    text = text.strip()[:MAX_TEXT] if isinstance(text, str) else ""

    con = base.connecta(cami_db)
    try:
        with con:
            if text:
                con.execute("INSERT INTO apat (data, quin, text) VALUES (?, ?, ?) "
                            "ON CONFLICT (data, quin) DO UPDATE SET text = excluded.text", (dia, quin, text))
            else:
                con.execute("DELETE FROM apat WHERE data = ? AND quin = ?", (dia, quin))
    finally:
        con.close()
