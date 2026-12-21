#!/usr/bin/env python3
"""
icloud.py — lectura dels calendaris d'iCloud per CalDAV.

Us:
    python3 icloud.py clau                 # demana l'Apple ID i la contrasenya d'aplicacio i les desa
    python3 icloud.py calendaris           # llista els calendaris del compte
    python3 icloud.py esdeveniments [dies] # prova: esdeveniments dels propers dies

La contrasenya es una contrasenya d'aplicacio d'Apple (account.apple.com >
Inici de sessio i seguretat > Contrasenyes d'aplicacio), mai la de l'Apple ID.
Es desa a CLAU (permisos 600) i no surt mai de la Raspberry.

Nomes biblioteca estandard.
"""

import base64
import getpass
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import configuracio as conf

CLAU = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icloud.json")
ARREL = "https://caldav.icloud.com/"
TIMEOUT = 20

NS = {
    "d": "DAV:",
    "c": "urn:ietf:params:xml:ns:caldav",
    "a": "http://apple.com/ns/ical/",
}


class ErrorICloud(Exception):
    pass


# ---------------------------------------------------------------- credencials

def desa_clau():
    print("Apple ID (correu) i contrasenya d'aplicacio. La contrasenya no es mostra mentre l'escrius.")
    usuari = input("Apple ID: ").strip()
    clau = getpass.getpass("Contrasenya d'aplicacio: ").strip()
    if not usuari or not clau:
        sys.exit("Cal l'Apple ID i la contrasenya.")
    # Es crea ja amb permisos 600: ningu mes de la Raspberry la pot llegir.
    fd = os.open(CLAU, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump({"usuari": usuari, "clau": clau}, f)
    print(f"Desada a {CLAU}. Provant la connexio...")
    for cal in llista_calendaris():
        print(f"  · {cal['nom']}")


def credencials():
    try:
        with open(CLAU, encoding="utf-8") as f:
            d = json.load(f)
    except OSError:
        raise ErrorICloud("falten les credencials d'iCloud (python3 icloud.py clau)")
    return d["usuari"], d["clau"]


# ---------------------------------------------------------------- CalDAV

def peticio(metode, url, cos=None, profunditat="0"):
    usuari, clau = credencials()
    capcalera = base64.b64encode(f"{usuari}:{clau}".encode()).decode()
    # urllib no segueix redireccions de PROPFIND/REPORT: les seguim a ma.
    for _ in range(5):
        req = urllib.request.Request(url, data=cos.encode("utf-8") if cos else None, method=metode)
        req.add_header("Authorization", f"Basic {capcalera}")
        req.add_header("Depth", profunditat)
        req.add_header("Content-Type", "application/xml; charset=utf-8")
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                return ET.fromstring(r.read())
        except urllib.error.HTTPError as e:
            if e.code in (301, 302, 307, 308) and e.headers.get("Location"):
                url = urllib.parse.urljoin(url, e.headers["Location"])
                continue
            if e.code == 401:
                raise ErrorICloud("iCloud no accepta l'Apple ID o la contrasenya d'aplicacio")
            raise ErrorICloud(f"iCloud ha respost {e.code} a {metode}")
        except (urllib.error.URLError, TimeoutError) as e:
            raise ErrorICloud(f"no es pot connectar amb iCloud: {e}")
    raise ErrorICloud("massa redireccions")


def href(arrel, cami, base):
    el = arrel.find(cami, NS)
    if el is None or not (el.text or "").strip():
        raise ErrorICloud(f"resposta inesperada d'iCloud ({cami})")
    return urllib.parse.urljoin(base, el.text.strip())


def casa_calendaris():
    r = peticio("PROPFIND", ARREL,
                '<d:propfind xmlns:d="DAV:"><d:prop><d:current-user-principal/></d:prop></d:propfind>')
    principal = href(r, ".//d:current-user-principal/d:href", ARREL)
    r = peticio("PROPFIND", principal,
                '<d:propfind xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">'
                '<d:prop><c:calendar-home-set/></d:prop></d:propfind>')
    return href(r, ".//c:calendar-home-set/d:href", principal)


def llista_calendaris():
    """Llista dels calendaris d'esdeveniments: [{nom, url, color}]."""
    casa = casa_calendaris()
    r = peticio("PROPFIND", casa,
                '<d:propfind xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav" xmlns:a="http://apple.com/ns/ical/">'
                '<d:prop><d:displayname/><d:resourcetype/><a:calendar-color/>'
                '<c:supported-calendar-component-set/></d:prop></d:propfind>',
                profunditat="1")
    llista = []
    for resp in r.findall("d:response", NS):
        if resp.find(".//d:resourcetype/c:calendar", NS) is None:
            continue
        components = [c.get("name") for c in resp.findall(".//c:supported-calendar-component-set/c:comp", NS)]
        if components and "VEVENT" not in components:
            continue          # llistes de recordatoris, no calendaris
        llista.append({
            "nom": (resp.findtext(".//d:displayname", "", NS) or "").strip(),
            "url": urllib.parse.urljoin(casa, resp.findtext("d:href", "", NS)),
            "color": (resp.findtext(".//a:calendar-color", "", NS) or "")[:7] or None,
        })
    return llista


def ics_entre(url, inici, fi):
    """Textos iCalendar dels esdeveniments entre dues dates, amb les repeticions ja expandides per iCloud."""
    fmt = lambda d: d.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    cos = (
        '<c:calendar-query xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">'
        '<d:prop><c:calendar-data>'
        f'<c:expand start="{fmt(inici)}" end="{fmt(fi)}"/>'
        '</c:calendar-data></d:prop>'
        '<c:filter><c:comp-filter name="VCALENDAR"><c:comp-filter name="VEVENT">'
        f'<c:time-range start="{fmt(inici)}" end="{fmt(fi)}"/>'
        '</c:comp-filter></c:comp-filter></c:filter>'
        '</c:calendar-query>'
    )
    r = peticio("REPORT", url, cos, profunditat="1")
    return [el.text for el in r.iterfind(".//c:calendar-data", NS) if el.text]


# ---------------------------------------------------------------- iCalendar

def linies(text):
    """Desplega les linies plegades (RFC 5545: continuacio amb espai o tabulador)."""
    sortida = []
    for l in text.replace("\r\n", "\n").split("\n"):
        if l[:1] in (" ", "\t") and sortida:
            sortida[-1] += l[1:]
        elif l:
            sortida.append(l)
    return sortida


def desescapa(v):
    return v.replace("\\n", "\n").replace("\\N", "\n").replace("\\,", ",").replace("\\;", ";").replace("\\\\", "\\")


def data_ical(valor, params, zona):
    """Retorna (datetime local, tot_el_dia)."""
    if params.get("VALUE") == "DATE" or (len(valor) == 8 and valor.isdigit()):
        return datetime.strptime(valor, "%Y%m%d").replace(tzinfo=zona), True
    if valor.endswith("Z"):
        d = datetime.strptime(valor, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
    else:
        try:
            tz = ZoneInfo(params["TZID"]) if "TZID" in params else zona
        except Exception:
            tz = zona
        d = datetime.strptime(valor, "%Y%m%dT%H%M%S").replace(tzinfo=tz)
    return d.astimezone(zona), False


def esdeveniments_ics(text, zona):
    """Esdeveniments d'un text iCalendar: [{uid, titol, lloc, inici, fi, tot_el_dia}]."""
    llista, actual = [], None
    for l in linies(text):
        if l == "BEGIN:VEVENT":
            actual = {}
            continue
        if l == "END:VEVENT":
            if actual and "inici" in actual and actual.get("estat") != "CANCELLED":
                if "fi" not in actual:
                    durada = timedelta(days=1) if actual["tot_el_dia"] else timedelta(0)
                    actual["fi"] = actual["inici"] + durada
                actual.pop("estat", None)
                llista.append(actual)
            actual = None
            continue
        if actual is None or ":" not in l:
            continue
        cap, valor = l.split(":", 1)
        nom, *trossos = cap.split(";")
        params = dict(t.split("=", 1) for t in trossos if "=" in t)
        if nom == "UID":
            actual["uid"] = valor
        elif nom == "SUMMARY":
            actual["titol"] = desescapa(valor).strip()
        elif nom == "LOCATION":
            actual["lloc"] = desescapa(valor).split("\n")[0].strip()
        elif nom == "STATUS":
            actual["estat"] = valor.upper()
        elif nom == "DTSTART":
            actual["inici"], actual["tot_el_dia"] = data_ical(valor, params, zona)
        elif nom == "DTEND":
            actual["fi"], _ = data_ical(valor, params, zona)
    return llista


def esdeveniments(inici, fi, noms=None, calendaris=None):
    """Esdeveniments entre dues dates locals, de tots els calendaris o nomes dels de `noms`.

    Si ja es te la llista de calendaris, es pot passar per estalviar les peticions.
    """
    zona = ZoneInfo(conf.ZONA)
    tots = []
    for cal in calendaris if calendaris is not None else llista_calendaris():
        if noms is not None and cal["nom"] not in noms:
            continue
        for text in ics_entre(cal["url"], inici, fi):
            for e in esdeveniments_ics(text, zona):
                e["calendari"] = cal["nom"]
                tots.append(e)
    tots.sort(key=lambda e: (e["inici"], not e["tot_el_dia"]))
    return tots


def main():
    ordre = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        if ordre == "clau":
            desa_clau()
        elif ordre == "calendaris":
            for c in llista_calendaris():
                print(f"{c['nom']:30} {c['color'] or '':8} {c['url']}")
        elif ordre == "esdeveniments":
            dies = int(sys.argv[2]) if len(sys.argv) > 2 else 7
            zona = ZoneInfo(conf.ZONA)
            avui = datetime.combine(date.today(), datetime.min.time(), zona)
            for e in esdeveniments(avui, avui + timedelta(days=dies)):
                hora = "tot el dia" if e["tot_el_dia"] else e["inici"].strftime("%H:%M")
                print(f"{e['inici']:%a %d} {hora:>10}  {e.get('titol', '(sense titol)'):40} [{e['calendari']}]")
        else:
            print(__doc__)
    except ErrorICloud as e:
        sys.exit(f"Error: {e}")


if __name__ == "__main__":
    main()
