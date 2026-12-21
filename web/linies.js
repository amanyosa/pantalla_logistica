// linies.js — línies de logística editables (hora · text · persona), per a
// la pàgina Setmana base i per a Planificar. Cada canvi es desa sol.
//
// liniaEditable(l, opcions) torna un <div class="linia">:
//   l        -> {id?, hora, text, persona, base?, treta?}
//   opcions  -> {
//     persones: {clau: {nom, color}},
//     desa(cos) -> Promise<{id} | null>   (cos = {id?, hora, text, persona})
//     treu()    -> Promise                 (botó ✕)
//     recupera() -> Promise                (botó ↺, per a les línies tretes)
//     marcaExtra: true -> ratlla a l'esquerra si la línia no ve de la base
//   }

function liniaEditable(l, o) {
  const fes = (etiqueta, classe) => { const e = document.createElement(etiqueta); if (classe) e.className = classe; return e; };
  const ordre = [...Object.keys(o.persones), null];
  const color = (p) => (p && o.persones[p] ? o.persones[p].color : null);

  const fila = fes("div", "linia" + (l.treta ? " treta" : "") + (o.marcaExtra && l.id && !l.base ? " extra" : ""));
  const hora = fes("input", "lh");
  hora.value = l.hora || "";
  hora.placeholder = "—";
  hora.title = "Hora (opcional), p. ex. 16:30";
  // El text és un textarea que creix amb el contingut, perquè no es talli.
  const text = fes("textarea", "lt");
  text.rows = 1;
  text.value = l.text || "";
  text.placeholder = "què…";
  const creix = () => { text.style.height = "auto"; text.style.height = text.scrollHeight + "px"; };
  text.addEventListener("input", creix);
  requestAnimationFrame(creix);
  const qui = fes("button", "lp");
  qui.type = "button";
  qui.title = "Qui ho fa: toqueu per canviar-ho";
  const treu = fes("button", "lx");
  treu.type = "button";

  function pintaPersona() {
    const c = color(l.persona);
    qui.textContent = l.persona ? o.persones[l.persona].nom[0] : "–";
    qui.style.background = c || "";
    qui.style.color = c ? "#fff" : "";
    text.style.color = c || "";
  }
  pintaPersona();

  async function desa() {
    if (!text.value.trim()) return;                  // una línia nova sense text encara no es desa
    const r = await o.desa({ id: l.id, hora: hora.value, text: text.value, persona: l.persona });
    if (!r) return;
    l.id = r.id;
    hora.value = r.hora || "";                       // com l'ha entesa el servidor: "16" -> "16:00"
    l.text = text.value.trim();
    treu.hidden = false;
  }

  hora.onchange = desa;
  text.onchange = desa;
  for (const i of [hora, text]) {
    i.onkeydown = (e) => { if (e.key === "Enter") { e.preventDefault(); i.blur(); } };
  }
  qui.onclick = async () => {
    l.persona = ordre[(ordre.indexOf(l.persona) + 1) % ordre.length];
    pintaPersona();
    if (l.id) await desa();
  };

  if (l.treta) {
    treu.textContent = "↺";
    treu.title = "Tornar-la a posar aquesta setmana";
    treu.onclick = () => o.recupera();
    hora.disabled = text.disabled = qui.disabled = true;
  } else {
    treu.textContent = "✕";
    treu.title = "Treure-la";
    treu.hidden = !l.id;
    treu.onclick = () => o.treu();
  }

  fila.append(hora, text, qui, treu);
  return fila;
}

// Botó "+ afegir": posa una línia buida abans del botó i hi posa el cursor.
function botoAfegir(contenidor, novaLinia) {
  const b = document.createElement("button");
  b.type = "button";
  b.className = "lafegir";
  b.textContent = "+ afegir";
  b.onclick = () => {
    const fila = novaLinia();
    contenidor.insertBefore(fila, b);
    fila.querySelector(".lt").focus();
  };
  return b;
}
