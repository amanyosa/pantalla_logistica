# Full de ruta

Fases per construir la pantalla de casa. Cada fase acaba amb una cosa que funciona i es pot fer servir, i no es passa a la següent sense confirmació. L'ordre va de més útil i segur a més arriscat: la integració amb l'Esclat, que depèn d'una API no oficial, va al final, i la resta funciona sense ella.

Els wireframes de referència són a `wireframes/` (comenceu per `wireframes/index.html`).

---

## Fase 0 · Base i desplegament

Un servidor buit que ja viu a la Raspberry, amb còpies de seguretat des del primer dia.

- Estructura del projecte: `servidor.py` (biblioteca estàndard de Python), `web/` amb l'HTML i `pantalla.db` (SQLite).
- Esquema inicial de la base de dades i migracions senzilles (`base.py`, versió a `PRAGMA user_version`).
- `desplega.sh` al Mac: copia els fitxers a la Raspberry amb `rsync` i reinicia el servei.
- `pantalla.service` com a servei d'usuari de systemd, al port 8081, perquè `desplega.sh` el pugui reiniciar sense `sudo`. Necessita `loginctl enable-linger <usuari>` una sola vegada.
- `copia.sh`: a les 3 cada nit, recuperació cada hora i en arrencar, fitxer d'estat. Destí: `/media/copies-pantalla`.
- `GET /api/estat`: versió, hora del servidor i estat de les còpies que es vigilen.

**Criteri d'acceptació:** `http://<raspberry>:8081` respon des de l'iPad i des de l'ordinador; `desplega.sh` actualitza la Raspberry amb una ordre; la còpia de la nit apareix al disc.

---

## Fase 1 · Tauleta amb l'agenda real

La pantalla principal de la tauleta, només de lectura, amb dades reals d'iCloud.

- Connexió als calendaris d'iCloud per CalDAV, amb una contrasenya d'aplicació d'Apple desada a la Raspberry (`icloud.json`, permisos 600, fora de git). Les repeticions les expandeix iCloud.
- Sincronització cada 5 minuts al servidor i memòria cau a la base de dades: si iCloud no respon, la tauleta continua mostrant l'última còpia i diu de quan és.
- Assignació de colors per calendari: cada persona amb el seu color, la resta en gris.
- Pàgina **Configuració** (`/configuracio.html`, des de l'ordinador): quins calendaris d'iCloud es mostren i de qui és cadascun. `configuracio.py` només en té el valor inicial.
- Graella dl–dg amb diumenge sota dissabte, dia d'avui destacat i dies passats atenuats.
- Fila del menjador de l'escola: el menú escolar fix de cada dia de la setmana, desat a la configuració.
- Fila del menú, buida de moment (s'omple a la fase 3).
- Capçalera: hora, data i temps (Open-Meteo, sense clau).
- Pantalla apagada (negre) de 22:30 a 7:00. Avís vermell a la capçalera si alguna còpia porta més d'un dia fallant.
- Pensada per a l'iPad en mode "Accés guiat" o afegida a la pantalla d'inici.

**Criteri d'acceptació:** l'iPad mostra la setmana real d'iCloud amb els colors correctes; si es desconnecta la xarxa de la Raspberry, la tauleta no es queda en blanc.

---

## Fase 2 · Tasques

El full del trimestre, viu.

- Model: plantilla mensual (tasca, responsable, setmanes S1–S4, variant per setmana), trimestrals (mes orientatiu opcional), puntuals i "aquest mes".
- Generació automàtica de les tasques de cada setmana. Una setmana és del mes on cau el seu dijous (del 19 al 25 d'octubre és la 4; del 26 d'octubre a l'1 de novembre, la 5a d'octubre). La 5a setmana del mes queda buida.
- Les puntuals fetes s'amaguen de la tauleta i queden ratllades a la pàgina fins a final de trimestre.
- Les no fetes passen a la setmana següent, marcades com a endarrerides, sense duplicar-se.
- Les trimestrals tornen a pendents en començar el trimestre.
- Pàgina **Tasques** a l'ordinador: plantilla, llistes i vista del trimestre; canviar una setmana concreta.
- Columna de tasques a la tauleta: marcar amb un toc (també des de l'ordinador).
- Importació del full de tasques en paper com a plantilla inicial (`TASQUES_INICIALS` a les dades de casa).

**Criteri d'acceptació:** la setmana actual de la tauleta coincideix amb el full en paper; marcar una tasca a la tauleta es veu a l'ordinador i al revés.

---

## Fase 3 · Menú i Planificar

El ritual del diumenge al vespre, sense compra encara.

- Model: menú per setmana, dinar i sopar per dia, amb text lliure (les receptes arriben a la fase 4).
- Pàgina **Planificar** a l'ordinador (`/planificar.html`): de divendres en endavant obre la setmana vinent, i la resta de dies, la setmana actual. Menú en blanc, l'agenda d'iCloud per repassar-la, les tasques de la setmana (les endarrerides incloses), on es poden treure, canviar de responsable o afegir.
- La tauleta mostra el menú a la fila de dalt de la graella.
- Navegació entre setmanes (anterior / següent).

**Criteri d'acceptació:** un diumenge real es planifica tota la setmana des de l'ordinador i dilluns la tauleta la mostra.

---

## Fase 4 · Receptari

- Model: recepta (nom, tipus, ingredients amb quantitat i unitat), historial de quan s'ha cuinat.
- Pàgina **Receptari**: llista amb cercador i filtres per tipus, fitxa de recepta, edició.
- Recepta nova escrivint o enganxant text lliure, i des d'un enllaç web. **Decisió a prendre a l'inici de la fase:**
  - Enllaç web: es llegeixen les dades estructurades de la pàgina (`schema.org/Recipe`), que tenen la majoria de webs de receptes. No cal res extern.
  - Text lliure: un analitzador senzill de línies tipus "400 g macarrons", o bé l'API de Claude per endreçar-lo millor (requereix una clau i una mica de cost per recepta).
- Planificar: autocompletat de receptes a les caselles del menú i casella enllaçada (📖).
- L'historial s'apunta sol quan una recepta surt al menú.
- Càrrega inicial de les receptes habituals que surten a la vostra graella.

**Criteri d'acceptació:** les receptes de la setmana es poden triar del receptari i cada una sap quins ingredients porta.

---

## Fase 5 · Llista de la compra

Útil encara que no hi hagi connexió amb l'Esclat.

- Suma dels ingredients de tots els àpats enllaçats a receptes i de les tasques de cuina ("Fer iogurts").
- Rebost: llista de coses de casa que no surten soles; a Planificar, checklist de què s'ha acabat.
- Afegir a mà el que s'ha apuntat a la llibreta.
- Llista agrupada per seccions, per copiar o consultar des del mòbil a l'hora de fer la comanda.

**Criteri d'acceptació:** el diumenge surt una llista completa i correcta sense haver d'escriure res que ja estigui al menú.

---

## Fase 6 · Esclat

La part més fràgil, per això va l'última.

- Investigació amb una sessió real: vosaltres inicieu sessió a l'Esclat i afegiu un producte a una llista mentre es miren les crides que fa la web. Sense això no es pot començar.
- Associació ingredient → producte de l'Esclat, triada el primer cop i recordada (pàgina **Rebost i productes**).
- Arrodoniment de quantitats a pots i paquets.
- Botó "Enviar a la llista de l'Esclat": crea o actualitza la llista "Setmana NN" al vostre compte. La comanda i el pagament els feu sempre vosaltres.
- Sessió iniciada per vosaltres a la Raspberry; avís quan caduqui. Cap contrasenya desada.

**Criteri d'acceptació:** després de planificar, la llista apareix a l'Esclat amb els productes i quantitats correctes.

---

## Fora d'abast de moment

- Afegir a la compra des del mòbil durant la setmana (es continua fent amb la llibreta).
- Accés des de fora de casa (Tailscale).
- Propostes automàtiques de menú.
- Ajustar quantitats segons qui menja a casa.
- Ús per part dels nens.
