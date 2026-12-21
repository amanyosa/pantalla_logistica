# Pantalla de casa

Web per organitzar la casa: una tauleta a la cuina mostra la setmana (menú, agenda d'iCloud i tasques), i des de l'ordinador es planifica cada diumenge al vespre, es gestiona el receptari i les tasques, i es prepara la llista de la compra per a l'Esclat online.

## Documentació

| Fitxer | Contingut |
|---|---|
| `docs/ROADMAP.md` | Fases, criteris d'acceptació i decisions pendents |
| `wireframes/index.html` | Wireframes acordats de totes les pantalles (són l'especificació d'interfície) |

## Qui ho fa servir

- Dues persones adultes, cadascuna amb el seu color. La resta de persones de l'agenda surten en gris. Els nens no la fan servir.
- La tauleta només mostra i marca tasques (i canvia qui les fa); tot el que s'edita es fa des de l'ordinador.

## Dades de casa

- Les dades d'una casa concreta (persones, calendaris, escola, lloc del temps, còpies, tasques i plats inicials) són a `dades_casa.py`, que no es puja. `dades_exemple.py` en té unes d'inventades i és el que es fa servir si no hi ha `dades_casa.py`.
- On és la Raspberry per desplegar: `desplega.local` o la variable `PANTALLA_RPI`.
- Els detalls d'aquesta casa per a Claude són a `CLAUDE.local.md`, que tampoc es puja.
- **Cap nom, adreça, IP ni dada de la família al repositori**: ni al codi, ni als comentaris, ni als wireframes (que fan servir noms inventats).

## Convencions (obligatòries)

- **Només biblioteca estàndard de Python**, sense dependències a instal·lar.
- **SQLite** per a les dades, a la targeta SD (ext4). Mai la base viva al disc dur: és exFAT, sense journaling.
- Web sense build ni CDN: HTML, CSS i JS dins de `web/`. L'única excepció és la font Poppins de Google Fonts, que ja surt als wireframes.
- **Interfície en català.** Codi i comentaris en català.
- Estètica dels wireframes: Poppins, majúscules, grisos plans, línia de punts entre dinar i sopar, sense ombres. Colors només per a les persones.
- Paràmetres ajustables (horaris, port, rutes) agrupats a `configuracio.py`; les dades de casa, a `dades_casa.py`.
- Cap contrasenya ni clau al codi ni al repositori.

## Manera de treballar

- Treballa **fase per fase** segons `docs/ROADMAP.md`.
- En acabar cada fase, **atura't i resumeix** què s'ha fet i què cal provar. No comencis la fase següent sense confirmació.
- Les decisions marcades com a "Decisió a prendre" al ROADMAP es pregunten a l'inici de la fase, no s'assumeixen.
- Qualsevol canvi d'interfície que no surti als wireframes es proposa abans d'implementar-lo.

## Raspberry

- Raspberry Pi amb Debian i Python 3, servei d'usuari de systemd al **port 8081**.
- Disc dur a `/media` per a les còpies (`/media/copies-pantalla`). La base viva sempre a la targeta SD.
- `sudo` demana contrasenya: les ordres amb `sudo` les executa la persona, no Claude.
