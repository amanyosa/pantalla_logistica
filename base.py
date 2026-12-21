"""
base.py — esquema de la base de dades de la pantalla i migracions.

La versio de l'esquema es guarda a PRAGMA user_version. Cada migracio
s'aplica una sola vegada i en ordre; per canviar l'esquema, s'afegeix
una migracio nova al final de MIGRACIONS, mai es modifica una d'antiga.
"""

import json
import sqlite3

MIGRACIONS = [
    # 1 · Ajustos generals (clau -> valor en JSON), p. ex. el menu de l'escola.
    """
    CREATE TABLE ajust (
        clau  TEXT PRIMARY KEY,
        valor TEXT NOT NULL
    );
    """,
    # 2 · Agenda d'iCloud: copia local de l'ultima sincronitzacio bona.
    #     Dates en ISO local (Europe/Madrid). fi es exclusiu.
    """
    CREATE TABLE esdeveniment (
        id         INTEGER PRIMARY KEY,
        calendari  TEXT NOT NULL,
        titol      TEXT NOT NULL,
        lloc       TEXT,
        inici      TEXT NOT NULL,
        fi         TEXT NOT NULL,
        tot_el_dia INTEGER NOT NULL
    );
    CREATE INDEX esdeveniment_inici ON esdeveniment (inici);
    """,
    # 3 · Tasques. `plantilla` i `trimestral` diuen que toca fer; `tasca` son
    #     les tasques concretes de cada periode, que es poden marcar com a fetes.
    #     persona: clau de PERSONES o NULL (sense assignar).
    """
    CREATE TABLE plantilla (
        id       INTEGER PRIMARY KEY,
        nom      TEXT NOT NULL,
        persona  TEXT,
        setmanes TEXT NOT NULL DEFAULT '',      -- setmanes del mes, p. ex. '1,3'
        variants TEXT NOT NULL DEFAULT '{}',    -- nom per setmana, p. ex. {"2": "Fer pa de motlle"}
        ordre    INTEGER NOT NULL DEFAULT 0
    );
    CREATE TABLE trimestral (
        id      INTEGER PRIMARY KEY,
        nom     TEXT NOT NULL,
        persona TEXT,
        mes     INTEGER,                        -- 1..3 dins del trimestre, o NULL
        ordre   INTEGER NOT NULL DEFAULT 0
    );
    CREATE TABLE tasca (
        id            INTEGER PRIMARY KEY,
        tipus         TEXT NOT NULL CHECK (tipus IN ('setmana', 'trimestre', 'puntual', 'mes')),
        nom           TEXT NOT NULL,
        persona       TEXT,
        plantilla_id  INTEGER REFERENCES plantilla (id) ON DELETE SET NULL,
        trimestral_id INTEGER REFERENCES trimestral (id) ON DELETE SET NULL,
        periode       TEXT,     -- setmana: dilluns 'AAAA-MM-DD'; trimestre: 'AAAA-T4'; mes: 'AAAA-MM'; puntual: NULL
        feta          TEXT,     -- quan es va marcar com a feta
        esborrada     INTEGER NOT NULL DEFAULT 0,
        creada        TEXT NOT NULL
    );
    -- Una sola tasca per plantilla i setmana (i per trimestral i trimestre):
    -- si es treu d'una setmana concreta, queda esborrada i no torna a sortir.
    CREATE UNIQUE INDEX tasca_plantilla ON tasca (plantilla_id, periode) WHERE plantilla_id IS NOT NULL;
    CREATE UNIQUE INDEX tasca_trimestral ON tasca (trimestral_id, periode) WHERE trimestral_id IS NOT NULL;
    CREATE INDEX tasca_periode ON tasca (tipus, periode);
    """,
    # 4 · Menu: dinar i sopar de cada dia, en text lliure (les receptes arriben a la fase 4).
    """
    CREATE TABLE apat (
        data TEXT NOT NULL,                     -- 'AAAA-MM-DD'
        quin TEXT NOT NULL CHECK (quin IN ('dinar', 'sopar')),
        text TEXT NOT NULL,
        PRIMARY KEY (data, quin)
    );
    """,
    # 5 · Setmana base. `logistica_base` es el que es repeteix cada setmana
    #     (dia 0 = dilluns); `logistica` son les linies de cada data, copiades
    #     de la base o afegides a ma; `logistica_setmana`, les setmanes ja copiades.
    #     hora: 'HH:MM' o NULL. persona: clau de PERSONES o NULL (gris).
    """
    CREATE TABLE logistica_base (
        id      INTEGER PRIMARY KEY AUTOINCREMENT,  -- un id esborrat no es reaprofita
        dia     INTEGER NOT NULL CHECK (dia BETWEEN 0 AND 6),
        hora    TEXT,
        text    TEXT NOT NULL,
        persona TEXT
    );
    CREATE TABLE logistica (
        id      INTEGER PRIMARY KEY AUTOINCREMENT,
        data    TEXT NOT NULL,                  -- 'AAAA-MM-DD'
        hora    TEXT,
        text    TEXT NOT NULL,
        persona TEXT,
        base_id INTEGER REFERENCES logistica_base (id) ON DELETE SET NULL,
        treta   INTEGER NOT NULL DEFAULT 0      -- treta d'aquesta setmana (nomes les de la base)
    );
    CREATE INDEX logistica_data ON logistica (data);
    CREATE TABLE logistica_setmana (
        dilluns TEXT PRIMARY KEY
    );
    """,
    # 6 · Plats per suggerir a Planificar. Les vegades son les de l'historic
    #     d'abans de la pantalla (el PDF de plannings); les d'ara es compten
    #     directament de la taula `apat`.
    """
    CREATE TABLE plat (
        id     INTEGER PRIMARY KEY AUTOINCREMENT,
        nom    TEXT NOT NULL UNIQUE,
        dinar  INTEGER NOT NULL DEFAULT 0,
        sopar  INTEGER NOT NULL DEFAULT 0
    );
    """,
]


def llegeix_ajust(con, clau, defecte=None):
    fila = con.execute("SELECT valor FROM ajust WHERE clau = ?", (clau,)).fetchone()
    return json.loads(fila["valor"]) if fila else defecte


def desa_ajust(con, clau, valor):
    con.execute("INSERT INTO ajust (clau, valor) VALUES (?, ?) "
                "ON CONFLICT (clau) DO UPDATE SET valor = excluded.valor",
                (clau, json.dumps(valor, ensure_ascii=False)))


def connecta(cami):
    con = sqlite3.connect(cami, timeout=10)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def versio(con):
    return con.execute("PRAGMA user_version").fetchone()[0]


def migra(cami):
    """Porta la base a l'ultima versio. Retorna (versio_abans, versio_ara)."""
    con = connecta(cami)
    try:
        abans = versio(con)
        for n, sql in enumerate(MIGRACIONS[abans:], start=abans + 1):
            # Tot dins d'una transaccio: o s'aplica la migracio sencera
            # amb el canvi de versio, o no s'aplica res.
            con.executescript(f"BEGIN;\n{sql}\nPRAGMA user_version = {n};\nCOMMIT;")
        return abans, versio(con)
    finally:
        con.close()
