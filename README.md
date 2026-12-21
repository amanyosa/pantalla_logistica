# Pantalla de casa

Una web per organitzar la setmana d'una família. Una tauleta penjada a la cuina mostra la setmana: el menú, l'agenda i les tasques de casa. Des de l'ordinador es planifica la setmana (el diumenge al vespre, per exemple), es gestionen les tasques i es prepara el que es repeteix cada setmana.

Funciona en una Raspberry Pi de casa, sense cap servei al núvol, i només fa servir la biblioteca estàndard de Python.

- **Tauleta:** la setmana de dilluns a diumenge, amb el menú del menjador de l'escola, el dinar i el sopar de cada dia, i la logística i l'agenda d'iCloud. Lliscant cap a l'esquerra es veuen les tasques, que es marquen amb un toc.
- **Ordinador:** les pàgines per planificar la setmana, gestionar les tasques, definir la setmana base i configurar els calendaris.

La interfície és en català.

## Què fa

### Tauleta (`/`)

- **La setmana sencera, de dilluns a diumenge.** Per a cada dia hi ha el menú del menjador de l'escola, el dinar i el sopar (separats per una línia de punts), i la logística i l'agenda. Avui surt destacat i els dies passats surten atenuats.
- **Colors per persona.** Cada persona adulta té el seu color. La resta de l'agenda (avis, cangurs, coses dels nens) surt en gris.
- **Capçalera:** l'hora, la data, el número de setmana, el temps d'avui i de demà, i avisos quan hi ha tasques endarrerides o quan la còpia de seguretat falla.
- **Tasques.** Lliscant cap a l'esquerra es veuen les tasques de la setmana, del trimestre, del mes i les puntuals.
  - **Un toc** marca una tasca com a feta.
  - **Mantenir-la premuda** permet canviar qui la fa.
  - **Torna sola:** si no es toca res, al cap d'un minut torna a l'agenda.
- **La setmana vinent.** Tocant l'hora, la data o el número de setmana es veu la setmana vinent, amb una etiqueta «LA VINENT». Al cap d'un minut sense tocar res torna sola a la d'ara.
- **De nit** (per defecte, de 22:30 a 7:00) la pantalla es posa negra.

### Ordinador

Les pàgines s'obren amb el menú de quatre punts que hi ha a sota de la tauleta, o directament per l'adreça. Aquest menú només surt als navegadors amb ratolí; a la tauleta no.

| Pàgina | Què s'hi fa |
|---|---|
| **Planificar** (`/planificar.html`) | El menú de la setmana, amb els plats que ja heu fet suggerits mentre escriviu. També la logística de la setmana, l'agenda d'iCloud, les tasques de la setmana (treure, afegir o canviar qui les fa) i la comparativa de l'any de qui ha fet quantes tasques. Del divendres en endavant s'obre la setmana vinent. |
| **Tasques** (`/tasques.html`) | La plantilla mensual (quines tasques toquen cada setmana del mes i qui les fa), les trimestrals, les puntuals i les del mes. |
| **Setmana base** (`/setmana-base.html`) | El que es repeteix cada setmana: el menú del menjador de l'escola i la logística de cada dia (qui porta i recull els nens, extraescolars, cangurs…). Es copia sola a cada setmana nova, i a Planificar es pot retocar només per a aquella setmana. |
| **Configuració** (`/configuracio.html`) | Quins calendaris d'iCloud es mostren i de qui és cadascun. |

Des de la pantalla principal, l'opció **Imprimir la setmana** del menú treu una pàgina A4 apaïsada amb tota la setmana, o la desa en PDF. Va bé per si la tauleta falla.

### Com funcionen les tasques

- **Setmanes del mes.** Una setmana és del mes on cau el seu dijous, i es numeren de l'1 al 4 (S1–S4). La cinquena setmana d'un mes no té tasques de plantilla.
- **Endarrerides.** Les tasques de la setmana que no es fan passen a la setmana següent marcades com a endarrerides, sense duplicar-se.
- **Trimestrals.** Tornen a sortir com a pendents cada trimestre.
- **Resum de l'any.** En començar l'any, el servidor desa el resum de l'any anterior a `~/pantalla/anys/tasques-AAAA.csv`: qui ha fet quantes tasques, per tipus i per mes. Si el disc dur de les còpies està muntat, també en desa una còpia a `/media/copies-pantalla/anys/`.

### Còpies de seguretat

- **Quan:** cada nit a les 3, `copia.sh` copia la base de dades al disc dur i en guarda 30 dies.
- **Si se'n perd una:** si una nit no s'ha pogut fer (la Raspberry apagada o el disc sense muntar), es recupera sola en la comprovació de cada hora o en arrencar.
- **Avís:** si la còpia més nova té més de 26 hores, la tauleta avisa en vermell.

## Què cal

- **Una Raspberry Pi**, o qualsevol ordinador amb Linux, amb Python 3 (s'ha provat amb la 3.13), `systemd`, `rsync`, `sqlite3` i `cron`. S'ha fet servir amb una Raspberry Pi 4 i Debian 13.
- **Un disc dur** per a les còpies, muntat a `/media`. És opcional: sense disc, la pantalla funciona igual, però no fa còpies i avisa que no se n'ha fet cap.
- **Un compte d'iCloud** amb els calendaris, si voleu l'agenda. També és opcional.
- **Una tauleta** amb un navegador a pantalla completa. S'ha fet servir una tauleta Android amb Fully Kiosk Browser, però també va bé un iPad amb «Accés guiat».
- **Un ordinador** amb `ssh` i `rsync` per desplegar-la. El Mac ja els porta.

No cal instal·lar cap paquet de Python. L'única cosa externa és la font Poppins, que es carrega de Google Fonts, i la previsió del temps, que ve d'[Open-Meteo](https://open-meteo.com) i no necessita cap clau.

## Instal·lació

Les ordres d'aquesta secció s'executen a l'ordinador, a la carpeta del projecte, llevat que es digui que són a la Raspberry.

### 1. Les dades de casa

Copieu les dades d'exemple i poseu-hi les vostres:

```bash
cp dades_exemple.py dades_casa.py
```

`dades_casa.py` no es puja mai al repositori, perquè està a `.gitignore`. S'hi defineix:

| Dada | Què és |
|---|---|
| `PERSONES` | Les persones que fan servir la pantalla, cadascuna amb una clau (per exemple `"anna"`), el nom i el color. Els colors són els únics de tota la interfície. |
| `ORDRE_TASQUES` | L'ordre en què surten les tasques de cada persona. |
| `CALENDARIS` | Els noms dels calendaris d'iCloud i de quina persona és cadascun. `None` vol dir gris. Només és el valor inicial: després es canvia a la pàgina Configuració. |
| `ESCOLA` | El nom de l'escola i el menú del menjador de dilluns a divendres. El menú també és el valor inicial: es canvia a Setmana base. |
| `TEMPS` | La ciutat i les coordenades per a la previsió del temps. |
| `COPIES` | Les còpies de seguretat que la pantalla vigila. Si a la mateixa Raspberry hi teniu altres serveis amb còpies, també s'hi poden afegir. |
| `TASQUES_INICIALS` | La plantilla de tasques per començar: les mensuals, amb les setmanes S1–S4 i variants per setmana; les trimestrals; i les puntuals. |
| `PLATS_HISTORIC` | Plats que ja feu habitualment, amb quantes vegades s'han fet a dinar i a sopar. Es fan servir per als suggeriments del menú. |

Si no creeu `dades_casa.py`, la pantalla funciona amb les dades inventades de `dades_exemple.py`.

Altres paràmetres que no són de cap casa concreta, com el port, la zona horària, l'horari de nit o cada quants minuts es llegeix l'agenda, són a `configuracio.py`.

### 2. On és la Raspberry

Escriviu l'usuari i l'adreça de la Raspberry a `desplega.local`, que tampoc es puja al repositori:

```bash
echo "usuari@192.168.1.50" > desplega.local
```

També es pot passar cada cop amb la variable `PANTALLA_RPI=usuari@ip`.

Cal poder-hi entrar per SSH amb una clau, sense contrasenya. Si encara no ho teniu configurat:

```bash
ssh-copy-id usuari@192.168.1.50
```

### 3. Desplegar

```bash
./desplega.sh
```

`desplega.sh` fa tot això:
- copia el codi i la web a `~/pantalla` de la Raspberry;
- instal·la el servei d'usuari `pantalla.service`;
- afegeix la còpia nocturna al `crontab` (només la primera vegada);
- reinicia el servei.

No toca mai les dades que hi ha a la Raspberry: la base de dades, les credencials d'iCloud ni els fitxers d'estat de les còpies.

Després, la pantalla ja respon a `http://<ip-de-la-raspberry>:8081`. Per actualitzar-la més endavant, n'hi ha prou de tornar a executar `./desplega.sh`.

### 4. Que arrenqui sola

El servei és d'usuari, perquè `desplega.sh` el pugui reiniciar sense `sudo`. Perquè arrenqui amb la Raspberry encara que ningú hi hagi entrat, cal executar aquesta ordre una sola vegada, a la Raspberry:

```bash
sudo loginctl enable-linger $USER
```

Si falta, `desplega.sh` us ho recordarà.

### 5. Tasques i plats inicials

A la Raspberry, carregueu les tasques i els plats de `dades_casa.py` a la base de dades:

```bash
cd ~/pantalla && python3 tasques.py importa-inicials pantalla.db
```

```bash
cd ~/pantalla && python3 plats.py importa-historic pantalla.db
```

- **Tasques:** només es carreguen si encara no n'hi ha cap. A partir d'aquí es gestionen a la pàgina Tasques.
- **Plats:** la importació es pot repetir sense duplicar res.

### 6. Calendaris d'iCloud

La pantalla llegeix els calendaris per CalDAV amb una **contrasenya d'aplicació** d'Apple, mai amb la contrasenya de l'Apple ID:

1. A [account.apple.com](https://account.apple.com), aneu a **Inici de sessió i seguretat › Contrasenyes d'aplicació** i creeu-ne una.
2. A la Raspberry, deseu l'Apple ID i aquesta contrasenya:

   ```bash
   cd ~/pantalla && python3 icloud.py clau
   ```

   Es desen a `~/pantalla/icloud.json`, amb permisos 600. No surten mai de la Raspberry ni es pugen al repositori.
3. Comproveu que es veuen els calendaris:

   ```bash
   cd ~/pantalla && python3 icloud.py calendaris
   ```

4. Reinicieu el servei perquè comenci a llegir l'agenda:

   ```bash
   systemctl --user restart pantalla
   ```

5. A la pàgina **Configuració**, trieu quins calendaris es mostren i de qui és cadascun.

L'agenda es torna a llegir cada 5 minuts, i es llegeixen la setmana actual i la següent. Si iCloud no respon, la tauleta continua mostrant l'última còpia i diu de quan és.

Sense contrasenya d'iCloud, la pantalla funciona igual, però sense agenda.

### 7. Disc dur per a les còpies

`copia.sh` desa les còpies a `/media/copies-pantalla`.

- **Cal muntar el disc a `/media`.** Perquè es pugui tornar a muntar sense `sudo` si un dia no hi és en arrencar, l'entrada de `/etc/fstab` ha de dur les opcions `user` i `nofail`.
- **La base de dades no es mou mai al disc dur.** Sempre ha de ser a la targeta SD, o en un altre sistema de fitxers amb *journaling*. Un disc en exFAT o FAT no aguanta bé una base SQLite viva.

### 8. La tauleta

Obriu `http://<ip-de-la-raspberry>:8081` en un navegador a pantalla completa:

- **Android:** [Fully Kiosk Browser](https://www.fully-kiosk.com), amb aquests ajustos:
  - aquesta adreça com a pàgina d'inici;
  - pantalla completa i orientació horitzontal;
  - que s'obri en engegar la tauleta;
  - que recarregui la pàgina quan torni la xarxa.

  La pantalla està pensada per a uns 960 × 600 píxels CSS. Per estalviar bateria, podeu programar l'encesa i l'apagada de la tauleta als ajustos d'Android.
- **iPad:** afegiu la pàgina a la pantalla d'inici i feu servir «Accés guiat».

Quan desplegueu una versió nova, recarregueu la pàgina de la tauleta.

## Desenvolupament

Per provar-la a l'ordinador, sense iCloud i amb una base de dades de prova:

```bash
python3 servidor.py --db prova.db --port 8091 --sense-agenda
```

I obriu `http://localhost:8091`.

| Fitxer | Què fa |
|---|---|
| `servidor.py` | Servidor HTTP i API JSON. A la capçalera hi ha la llista de tots els punts de l'API. |
| `base.py` | Esquema de la base de dades i migracions. Cada canvi és una migració nova al final de la llista, mai se'n modifica una d'antiga. |
| `configuracio.py` | Paràmetres ajustables. Llegeix `dades_casa.py` o, si no hi és, `dades_exemple.py`. |
| `agenda.py`, `icloud.py` | Agenda d'iCloud (CalDAV) i la setmana que es mostra. |
| `tasques.py` | Plantilla, generació de tasques de cada setmana, endarrerides i resum de l'any. |
| `logistica.py` | Setmana base i logística de cada setmana. |
| `menu.py`, `plats.py` | Menú de cada dia i plats suggerits. |
| `temps.py` | Previsió del temps (Open-Meteo). |
| `web/` | HTML, CSS i JS, sense cap pas de compilació. |
| `wireframes/` | Els esbossos de cada pantalla (comenceu per `wireframes/index.html`). |
| `docs/ROADMAP.md` | Fases del projecte i què queda per fer: receptari, llista de la compra… |

Convencions del projecte:
- només la biblioteca estàndard de Python;
- SQLite;
- web sense compilació ni CDN;
- interfície, codi i comentaris en català;
- estètica plana i en majúscules, en què els colors només són per a les persones.

## Llicència

[MIT](LICENSE).
