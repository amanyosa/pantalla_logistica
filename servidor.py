#!/usr/bin/env python3
"""
servidor.py — servidor de la pantalla de casa.

Us:
    python3 servidor.py --db pantalla.db --web web --port 8081

Punts:
    GET  /api/estat            -> versio, hora del servidor, estat de les copies i horari de nit
    GET  /api/setmana?dia=AAAA-MM-DD -> els 7 dies de la setmana amb l'agenda (per defecte, avui)
    GET  /api/temps            -> previsio d'avui i dema
    GET  /api/calendaris       -> calendaris d'iCloud i quins es mostren
    POST /api/calendaris       -> desa quins es mostren i de qui son, i torna a sincronitzar
    GET  /api/tasques/tauleta  -> tasques de la setmana, trimestre, puntuals i del mes
    GET  /api/tasques/tauleta/futura?setmanes=1..4 -> les tasques d'una setmana futura
    GET  /api/tasques          -> tot per a la pagina de tasques (plantilla, llistes, vista del trimestre)
    POST /api/tasca/feta       -> {id, feta} o {plantilla_id, periode, feta} d'una setmana futura
    POST /api/tasca            -> {tipus: puntual | mes | setmana, nom, persona, periode?}
    POST /api/tasca/treu       -> {id} o {plantilla_id, periode} per a una setmana futura
    POST /api/tasca/persona    -> {id, persona} o {plantilla_id, periode, persona}
    POST /api/tasca/persona/tauleta -> {id, persona}; torna el resum de la tauleta
    POST /api/tasques/fetes    -> {ids (o {plantilla_id, periode}), persona}: les marca fetes per aquesta persona; torna el resum de la tauleta
    GET  /api/planificar?dia=  -> setmana (agenda i menu) i tasques, per a la pagina de Planificar
    POST /api/apat             -> {data, quin: dinar | sopar, text}; text buit l'esborra
    GET  /api/plats            -> plats ja fets (historic i Planificar), amb les vegades a dinar i a sopar
    POST /api/plantilla        -> {id?, nom, persona, setmanes, variants}
    POST /api/plantilla/esborra, POST /api/trimestral, POST /api/trimestral/esborra
    GET  /api/setmana-base     -> menu del menjador de l'escola i logistica de cada dia de la setmana
    POST /api/setmana-base/escola   -> {dia: 0..6, text}
    POST /api/setmana-base/linia    -> {id?, dia, hora, text, persona} -> {id, hora}
    POST /api/setmana-base/esborra  -> {id}
    POST /api/logistica        -> {id?, data, hora, text, persona} -> {id, hora}  (una setmana concreta)
    POST /api/logistica/treu   -> {id};  POST /api/logistica/recupera -> {id}
    POST /api/logistica/torna-a-copiar -> {dilluns}
    GET /                      -> web/index.html
    GET /<fitxer>              -> web/<fitxer>

Nomes biblioteca estandard.
"""

import argparse
import glob
import threading
import json
import mimetypes
import os
import time
import urllib.parse
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import agenda
import base
import configuracio as conf
import logistica
import menu
import plats
import tasques
import temps

VERSIO = "0.6"

BASE = None
WEB = None
MAX_COS = 64 * 1024

# Per demanar una sincronitzacio fora d'hora (p. ex. en canviar els calendaris).
SINCRONITZA_ARA = threading.Event()


def fil_anys():
    """En arrencar i cada 6 hores: si ha comencat un any nou, desa el resum de tasques de l'anterior."""
    while True:
        try:
            for cami in tasques.desa_anys_passats(BASE):
                print(f"Resum de tasques desat a {cami}", flush=True)
        except Exception as e:
            print(f"No s'ha pogut desar el resum de l'any: {e!r}", flush=True)
        time.sleep(6 * 3600)


def fil_sincronitzacio():
    """Sincronitza l'agenda d'iCloud cada SINCRONITZA_MINUTS, o quan se li demana."""
    while True:
        try:
            estat = agenda.sincronitza(BASE)
            if estat.get("error"):
                print(f"Agenda: {estat['error']}", flush=True)
        except Exception as e:
            print(f"Agenda: error inesperat {e!r}", flush=True)
        SINCRONITZA_ARA.wait(conf.SINCRONITZA_MINUTS * 60)
        SINCRONITZA_ARA.clear()


# ---------------------------------------------------------------- copies

def estat_copia(nom, c):
    """Mira la copia mes nova al disc i l'ultim resultat de copia.sh.

    La data de la copia mes nova es el que mana: si el disc no esta muntat,
    o fa massa que no se'n fa cap, cal avisar encara que l'ultim estat digui OK.
    """
    fitxers = glob.glob(os.path.join(c["carpeta"], c["patro"]))
    darrera = max((os.path.getmtime(f) for f in fitxers), default=None)

    missatge = None
    try:
        with open(c["estat"], encoding="utf-8") as f:
            missatge = f.read().strip() or None
    except OSError:
        pass

    if darrera is None:
        hores = None
        alerta = True
    else:
        hores = round((time.time() - darrera) / 3600, 1)
        alerta = hores > conf.COPIA_MAX_HORES

    return {
        "nom": nom,
        "darrera": datetime.fromtimestamp(darrera).isoformat(timespec="seconds") if darrera else None,
        "hores": hores,
        "alerta": alerta,
        "missatge": missatge,
    }


# ---------------------------------------------------------------- API

def api_estat(_params):
    con = base.connecta(BASE)
    try:
        esquema = base.versio(con)
    finally:
        con.close()
    return {
        "versio": VERSIO,
        "esquema": esquema,
        "hora": datetime.now().isoformat(timespec="seconds"),
        "copies": [estat_copia(nom, c) for nom, c in conf.COPIES.items()],
        "nit": conf.NIT,
        "tornar_agenda_segons": conf.TORNAR_AGENDA_SEGONS,
    }


def api_setmana(params):
    dia = params.get("dia", [None])[0]
    try:
        d = date.fromisoformat(dia) if dia else date.today()
    except ValueError:
        raise ErrorPeticio("data no valida")
    return agenda.setmana(BASE, d)


def dia_param(params):
    dia = params.get("dia", [None])[0]
    try:
        return date.fromisoformat(dia) if dia else None
    except ValueError:
        raise ErrorPeticio("data no valida")


def api_tasques_futura(params):
    try:
        return tasques.tauleta_futura(BASE, int(params.get("setmanes", ["1"])[0]))
    except (ValueError, tasques.ErrorTasques):
        raise ErrorPeticio("setmana no valida")


def api_planificar(params):
    # Per defecte, de divendres en endavant ja es planifica la setmana vinent.
    avui = date.today()
    d = dia_param(params) or (avui + timedelta(days=7) if avui.weekday() >= 4 else avui)
    dl = agenda.dilluns_de(d)
    return {
        "setmana": agenda.setmana(BASE, dl),
        "tasques": tasques.planificar(BASE, dl),
        "anterior": (dl - timedelta(days=7)).isoformat(),
        "seguent": (dl + timedelta(days=7)).isoformat(),
        "dilluns": dl.isoformat(),
    }


def api_desa_apat(cos):
    try:
        menu.desa_apat(BASE, cos)
    except menu.ErrorMenu as e:
        raise ErrorPeticio(str(e))
    return {"ok": True}


def api_temps(_params):
    return temps.previsio()


def api_calendaris(_params):
    return agenda.calendaris_config(BASE)


def api_desa_calendaris(cos):
    try:
        agenda.desa_calendaris(BASE, cos.get("calendaris"))
    except ValueError as e:
        raise ErrorPeticio(str(e))
    SINCRONITZA_ARA.set()
    return agenda.calendaris_config(BASE)


class ErrorPeticio(Exception):
    """Error de qui fa la peticio (400), no del servidor."""


def accio_tasques(funcio, retorna=None):
    """Envolta una accio de tasques.py: errors de validacio -> 400, i torna l'estat nou."""
    def f(cos):
        try:
            funcio(BASE, cos)
        except tasques.ErrorTasques as e:
            raise ErrorPeticio(str(e))
        return (retorna or tasques.pagina)(BASE)
    return f


def accio_logistica(funcio):
    """Envolta una accio de logistica.py: errors de validacio -> 400."""
    def f(cos):
        try:
            return funcio(BASE, cos)
        except logistica.ErrorLogistica as e:
            raise ErrorPeticio(str(e))
    return f


RUTES_GET = {
    "/api/estat": api_estat,
    "/api/setmana": api_setmana,
    "/api/temps": api_temps,
    "/api/calendaris": api_calendaris,
    "/api/tasques/tauleta": lambda _p: tasques.tauleta(BASE),
    "/api/tasques/tauleta/futura": api_tasques_futura,
    "/api/tasques": lambda _p: tasques.pagina(BASE),
    "/api/planificar": api_planificar,
    "/api/setmana-base": lambda _p: logistica.setmana_base(BASE),
    "/api/plats": lambda _p: plats.suggeriments(BASE),
}

RUTES_POST = {
    "/api/calendaris": api_desa_calendaris,
    # La tauleta marca i rep el seu resum; la resta torna la pagina sencera.
    "/api/tasca/feta": accio_tasques(tasques.marca, tasques.tauleta),
    "/api/tasca": accio_tasques(tasques.afegeix_tasca),
    "/api/tasca/treu": accio_tasques(tasques.treu_tasca),
    "/api/tasca/persona": accio_tasques(tasques.canvia_persona),
    "/api/tasca/persona/tauleta": accio_tasques(tasques.canvia_persona, tasques.tauleta),
    "/api/tasques/fetes": accio_tasques(tasques.marca_diverses, tasques.tauleta),
    "/api/apat": api_desa_apat,
    "/api/plantilla": accio_tasques(tasques.desa_plantilla),
    "/api/plantilla/esborra": accio_tasques(tasques.esborra_plantilla),
    "/api/trimestral": accio_tasques(tasques.desa_trimestral),
    "/api/trimestral/esborra": accio_tasques(tasques.esborra_trimestral),
    "/api/setmana-base/escola": accio_logistica(logistica.desa_menu_escola),
    "/api/setmana-base/linia": accio_logistica(logistica.desa_linia_base),
    "/api/setmana-base/esborra": accio_logistica(logistica.esborra_linia_base),
    "/api/logistica": accio_logistica(logistica.desa_linia),
    "/api/logistica/treu": accio_logistica(logistica.treu_linia),
    "/api/logistica/recupera": accio_logistica(logistica.recupera_linia),
    "/api/logistica/torna-a-copiar": accio_logistica(logistica.torna_a_copiar),
}


# ---------------------------------------------------------------- HTTP

class Mans(BaseHTTPRequestHandler):
    server_version = f"pantalla/{VERSIO}"

    def log_request(self, code="-", size="-"):
        # Nomes les peticions amb error: la tauleta en fa moltes i no aporten res.
        if str(getattr(code, "value", code)).startswith(("4", "5")):
            super().log_request(code, size)

    def envia_json(self, dades, codi=200):
        cos = json.dumps(dades, ensure_ascii=False).encode("utf-8")
        self.send_response(codi)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cos)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(cos)

    def envia_fitxer(self, cami):
        # Res fora de la carpeta web: ni "..", ni enllacos que en surtin.
        arrel = os.path.realpath(WEB)
        ple = os.path.realpath(os.path.join(arrel, cami.lstrip("/")))
        if ple != arrel and not ple.startswith(arrel + os.sep):
            return self.envia_json({"error": "no trobat"}, 404)
        if os.path.isdir(ple):
            ple = os.path.join(ple, "index.html")
        if not os.path.isfile(ple):
            return self.envia_json({"error": "no trobat"}, 404)
        tipus = mimetypes.guess_type(ple)[0] or "application/octet-stream"
        if tipus.startswith("text/") or tipus in ("application/javascript", "application/json"):
            tipus += "; charset=utf-8"
        with open(ple, "rb") as f:
            cos = f.read()
        self.send_response(200)
        self.send_header("Content-Type", tipus)
        self.send_header("Content-Length", str(len(cos)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(cos)

    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        params = urllib.parse.parse_qs(url.query)
        funcio = RUTES_GET.get(url.path)
        if funcio:
            try:
                return self.envia_json(funcio(params))
            except ErrorPeticio as e:
                return self.envia_json({"error": str(e)}, 400)
            except Exception as e:
                self.log_error("error a %s: %r", url.path, e)
                return self.envia_json({"error": "error intern"}, 500)
        if url.path.startswith("/api/"):
            return self.envia_json({"error": "no trobat"}, 404)
        return self.envia_fitxer(urllib.parse.unquote(url.path))

    def do_POST(self):
        url = urllib.parse.urlsplit(self.path)
        funcio = RUTES_POST.get(url.path)
        if not funcio:
            return self.envia_json({"error": "no trobat"}, 404)
        llargada = int(self.headers.get("Content-Length") or 0)
        if llargada > MAX_COS:
            return self.envia_json({"error": "massa gran"}, 413)
        try:
            cos = json.loads(self.rfile.read(llargada) or b"{}")
            if not isinstance(cos, dict):
                raise ValueError
        except ValueError:
            return self.envia_json({"error": "JSON no valid"}, 400)
        try:
            return self.envia_json(funcio(cos))
        except ErrorPeticio as e:
            return self.envia_json({"error": str(e)}, 400)
        except Exception as e:
            self.log_error("error a %s: %r", url.path, e)
            return self.envia_json({"error": "error intern"}, 500)


def main():
    global BASE, WEB
    p = argparse.ArgumentParser(description="Servidor de la pantalla de casa")
    aqui = os.path.dirname(os.path.abspath(__file__))
    p.add_argument("--db", default=os.path.join(aqui, "pantalla.db"))
    p.add_argument("--web", default=os.path.join(aqui, "web"))
    p.add_argument("--port", type=int, default=conf.PORT)
    p.add_argument("--host", default="0.0.0.0")
    p.add_argument("--sense-agenda", action="store_true", help="no sincronitzar iCloud (proves al Mac)")
    a = p.parse_args()

    BASE, WEB = a.db, a.web
    abans, ara = base.migra(BASE)
    if abans != ara:
        print(f"Base migrada de la versio {abans} a la {ara}", flush=True)

    if not a.sense_agenda:
        threading.Thread(target=fil_sincronitzacio, daemon=True).start()
    threading.Thread(target=fil_anys, daemon=True).start()

    servidor = ThreadingHTTPServer((a.host, a.port), Mans)
    print(f"Pantalla {VERSIO} a http://{a.host}:{a.port}", flush=True)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
