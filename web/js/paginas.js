const pagina = $('#pagina');
const barra = (ancho, c = 'var(--neutra)') => `<i class="barrita" style="--w:${ancho.toFixed(1)}%;--c:${c}"></i>`;

const pie = () => `<footer class="pie"><a href="#/acerca">Acerca de Andemos</a>${BUZON ? '<a href="#/colabora">Sumar un lugar</a>' : ''}<p>Proyecto personal independiente, sin relación con Metro de Santiago.</p></footer>`;
const filtro = { texto: '', tipo: '', linea: '', con: new Set() };
const CON = {
  quiero: [MARCADOR, 'Quiero ir', quiereIr],
  abierto: [RELOJ, 'Abierto ahora', l => (turnosDel(l, hoy()) ?? []).some(([abre, cierra]) => abre <= ahora() && ahora() < cierra)],
  gratis: [ENTRADA, 'Gratis', l => l.gratis === 1 || l.gratis === 2, l => l.gratis === undefined, 'si cobran entrada'],
  accesible: [RUEDAS, 'Accesible', l => l.accesible === 1 || l.accesible === 2, l => l.accesible === undefined, 'cómo es el acceso en silla de ruedas'],
  agenda: [AGENDA, 'Actividades este mes', l => delMes(l, meses()[0]).length > 0],
};

function verLugares() {
  const chips = Object.entries(CON).filter(([k]) => k !== 'quiero' || quiero.length);
  const cuantos = t => Object.values(lugares).filter(l => l.tipo === t).length;
  pagina.innerHTML = `
    <div class="ancho">
      <h1>Lugares culturales</h1>
      ${BUZON ? '<p class="sumar">¿Falta uno? <a href="#/colabora">Pide que lo sumemos</a></p>' : ''}
      <div class="ficha-filtros">
        <input id="texto" type="search" placeholder="Lugar, actividad o comuna" aria-label="Buscar en la lista" value="${esc(filtro.texto)}">
        <select id="de-tipo" aria-label="Tipo de lugar"><option value="">Todos los tipos</option>${Object.keys(TIPOS).map(t => `<option value="${t}" ${filtro.tipo === t ? 'selected' : ''}>${TIPOS[t][0]} (${cuantos(t)})</option>`).join('')}</select>
        <select id="de-linea" aria-label="Línea de Metro"><option value="">Cualquier línea</option>${Object.values(lineas).map(l => `<option value="${l.id}" ${filtro.linea === l.id ? 'selected' : ''}>Cerca de la ${l.nombre}</option>`).join('')}<option value="lejos" ${filtro.linea === 'lejos' ? 'selected' : ''}>A más de 15 min del Metro</option></select>
        <span id="cuantos" aria-live="polite"></span>
      </div>
      <div class="con" id="con" role="group" aria-label="Mostrar solo">${chips.map(([k, [dibujo, nombre]]) => `<button data-con="${k}" aria-pressed="${filtro.con.has(k)}">${dibujo}${nombre}<em></em></button>`).join('')}${verMas(chips.length - 2)}</div>
      <p class="ojo-filtro" id="no-sabemos" hidden></p>
      <ul class="tabla" id="tabla"></ul>
      ${pie()}
    </div>`;
  const cambia = () => {
    Object.assign(filtro, { texto: $('#texto').value, tipo: $('#de-tipo').value, linea: $('#de-linea').value });
    pintarTabla();
  };
  $('.ficha-filtros').addEventListener('input', cambia);
  $('#con').addEventListener('click', ev => {
    const b = ev.target.closest('[data-con]');
    if (!b) return;
    filtro.con[filtro.con.has(b.dataset.con) ? 'delete' : 'add'](b.dataset.con);
    pintarTabla();
  });
  $('#tabla').addEventListener('click', ev => { if (ev.target.closest('[data-todos]')) { todos = !todos; pintarTabla(); } });
  pintarTabla();
}

function pintarTabla() {
  const q = plano(filtro.texto.trim());
  const orden = lineas[filtro.linea]?.estaciones;
  const base = Object.values(lugares)
    .filter(l => (!filtro.tipo || l.tipo === filtro.tipo) && (!q || plano([l.nombre, l.direccion, l.comuna].join(' ')).includes(q) || calzan(l, q).length))
    .map(l => ({ l, c: orden ? masCercana(l.id, orden) : l.cerca }))
    .filter(({ c }) => filtro.linea === 'lejos' ? !c : !orden || c);
  document.querySelectorAll('[data-con]').forEach(b => {
    b.setAttribute('aria-pressed', filtro.con.has(b.dataset.con));
    b.querySelector('em').textContent = base.filter(({ l }) => CON[b.dataset.con][2](l)).length;
  });
  const dudas = [...filtro.con].map(k => CON[k]).filter(c => c[3]).map(c => `De ${base.filter(({ l }) => c[3](l)).length} lugares todavía no sabemos ${c[4]}.`);
  $('#no-sabemos').hidden = !dudas.length;
  $('#no-sabemos').textContent = dudas.join(' ');
  const peso = l => Object.values(CON).filter(([, , cumple]) => cumple(l)).length + (l.resumen ? 1 : 0);
  const cumplen = base.filter(({ l }) => [...filtro.con].every(k => CON[k][2](l)))
    .sort((a, b) => peso(b.l) - peso(a.l) || (a.c?.min ?? 99) - (b.c?.min ?? 99) || a.l.nombre.localeCompare(b.l.nombre, 'es'));
  const conDatos = cumplen.filter(({ l }) => sabemos(l)), resto = cumplen.length - conDatos.length, filas = q || todos || !conDatos.length ? cumplen : conDatos;
  $('#cuantos').textContent = plural(filas.length, 'lugar', 'lugares');
  $('#tabla').innerHTML = filas.map(({ l, c }) => {
    const e = c && estaciones[c.estacion];
    const suyas = q ? calzan(l, q) : filtro.con.has('quiero') ? (l.actividades ?? []).filter((a, i, todas) => quiero.includes(claveDe(l, a)) && todas.findIndex(x => x.titulo === a.titulo) === i) : [];
    return `<li>
      <span class="ic">${icono(l.tipo)}</span>
      <div class="quien"><button data-ver="${esc(l.id)}"><b>${esc(l.nombre)}</b><small>${TIPOS[l.tipo][1]}<em class="largo">${[l.direccion, l.comuna].filter(Boolean).map(x => `, ${esc(x)}`).join('')}</em></small></button>${etiquetas(l)}${suyas.slice(0, 4).map(a => actividadDe(l, a)).join('')}</div>
      <div class="donde">${e ? `<button data-ir="estacion/${e.id}" data-marca="${esc(l.id)}">${e.lineas.map(insignia).join('')}<span>${esc(e.nombre)}, ${c.min} min</span></button>` : '<span class="lejano">A más de 15 min del Metro</span>'}</div>
      <div class="enlaces"><button class="mas largo" data-ver="${esc(l.id)}">Ver ficha</button>${comoLlegar(l, e)}${filtro.con.has('quiero') && !quiero.includes(l.id) ? '' : botonGuardar(l)}</div>
    </li>`;
  }).join('') + (resto && !q && conDatos.length ? `<li class="resto"><button data-todos>${todos ? 'Mostrar solo los que tienen información' : `Ver ${resto} más, de los que solo sabemos dónde están`}</button></li>` : '') || '<li class="vacio"><b>No encontré lugares con esos filtros.</b>' + (BUZON ? '<a href="#/colabora">¿Falta uno? Súmalo</a>' : '') + '</li>';
}

const mesConAnio = m => { const t = enPalabras(`${m}-01`, { ...MES, year: 'numeric' }); return t[0].toUpperCase() + t.slice(1); };

function verDatos() {
  const delLista = Object.values(lugares), todas = Object.values(estaciones);
  const cerca = delLista.filter(l => l.cerca).length, vacias = todas.filter(e => !e.cerca.length);
  const suyos = {};
  for (const l of delLista) if (l.cerca) suyos[l.cerca.estacion] = (suyos[l.cerca.estacion] ?? 0) + 1;
  const primeras = Object.entries(suyos).sort((a, b) => b[1] - a[1]).slice(0, 10).map(([id, n]) => [estaciones[id], n]);
  const proximas = delLista.reduce((n, l) => n + distintas((l.actividades ?? []).filter(a => a.hasta >= hoy())), 0);
  const barras = (filas, total) => `<ol class="barras">${filas.map(([texto, n, color, ir]) => `<li><${ir ? `button ${ir}` : 'div'}><span>${texto}</span><em>${n}</em>${barra(n / total * 100, color)}</${ir ? 'button' : 'div'}></li>`).join('')}</ol>`;
  const porLinea = Object.values(lineas).map(l => [insignia(l.id) + l.nombre, lugaresDeLinea(l.id).length, l.color, `data-ir="linea/${l.id}"`]);
  const porTipo = Object.keys(TIPOS).map(t => [icono(t) + TIPOS[t][0], delLista.filter(l => l.tipo === t).length]).sort((a, b) => b[1] - a[1]);
  const { meses: porMes, lugares: activos } = historial;
  const conMas = activos.filter(([id]) => lugares[id]).map(([id, n]) => [icono(lugares[id].tipo) + esc(lugares[id].nombre), n, , `data-ver="${esc(id)}"`]);

  pagina.innerHTML = `
    <div class="ancho">
      <h1>El Metro y la cultura en números</h1>
      <ul class="cifras">
        <li><b>${cerca}</b>de ${delLista.length} lugares están a 15 min o menos del Metro</li>
        <li><b>${todas.length - vacias.length}</b>de ${todas.length} estaciones tienen algo cerca</li>
        <li><b>${proximas}</b>actividades anotadas de hoy en adelante</li>
      </ul>
      <div class="tarjetas">
        <section><h2>Las 10 estaciones con más lugares</h2>
          <ol class="puestos">${primeras.map(([e, n], i) => `<li><button data-ir="estacion/${e.id}"><i>${i + 1}</i><span>${esc(e.nombre)}</span><span class="suyas">${e.lineas.map(insignia).join('')}</span><em>${n}</em></button></li>`).join('')}</ol><p>Cada lugar cuenta una sola vez, en la estación que le queda más cerca.</p></section>
        <section><h2>Las ${vacias.length} que no tienen nada cerca</h2>
          <dl class="vacias">${Object.values(lineas).map(l => [l, vacias.filter(e => e.lineas.includes(l.id))]).filter(([, v]) => v.length).map(([l, v]) => `<div><dt>${insignia(l.id)}</dt><dd>${v.map(e => `<button data-ir="estacion/${e.id}">${esc(e.nombre)}</button>`).join('')}</dd></div>`).join('')}</dl></section>
        <section><h2>Lugares por línea</h2>${barras(porLinea, Math.max(...porLinea.map(x => x[1])))}<p>Un lugar puede estar cerca de más de una.</p></section>
        <section><h2>Tipos de lugar</h2>${barras(porTipo, porTipo[0][1])}</section>
        <section><h2>Actividades por mes</h2>${barras(porMes.map(([m, n]) => [mesConAnio(m), n]), Math.max(1, ...porMes.map(x => x[1])))}<p>De este mes en adelante cuenta lo que ya está anunciado.</p></section>
        <section><h2>Lugares con más actividades</h2>${barras(conMas, conMas[0]?.[1])}<p>Desde diciembre de 2026. Cuentan los que publican su programación o se revisan a mano.</p></section>
        <section class="entera" id="cierres"><h2>Cierres de estaciones</h2><ul class="historial" id="historial"></ul></section>
      </div>
      ${pie()}
    </div>`;
  pintarHistorial();
}

function pintarHistorial() {
  const caja = $('#historial');
  if (!caja) return;
  const cierres = red?.historial ?? [];
  $('#cierres').hidden = !cierres.length;
  caja.innerHTML = cierres.slice(0, 10).map(c => `<li>${insignia(c.linea)}<div><b>${esc(estaciones[c.estacion]?.nombre ?? c.estacion)}</b><small>${dia(c.desde)}, ${hora(c.desde)} ${c.cortado ? '(no se sabe cuándo reabrió)' : c.hasta ? `a ${hora(c.hasta)}` : 'hasta ahora'}</small></div></li>`).join('');
}

function verAcerca() {
  pagina.innerHTML = `
    <div class="ancho">
      <h1>Qué hay cerca de tu estación</h1>
      <p class="entrada">Mucha gente pasa todos los días por una estación sin saber que tiene un museo a tres minutos. Andemos muestra qué hay alrededor de cada una y cuánto se demora uno caminando.</p>
      <div class="rejilla">
        <section><h2>Cómo se calculan los minutos</h2><p>Distancia en línea recta más un 30 %, a 80 metros por minuto. Es una aproximación: no considera cruces, rejas ni por qué salida sales. Para comparar viajes en Metro se cuentan 2 minutos por estación y 5 por transbordo. Para avisar si alcanzas a volver se usa el <a href="https://www.metro.cl/el-viaje/horarios-y-tarifas" target="_blank" rel="noopener">horario del Metro</a>, que cierra a las 23:00.</p></section>
        <section><h2>De dónde salen los datos</h2><p>El mapa y los lugares son de colaboradores de <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a>. Algunas redes sociales vienen de <a href="https://www.wikidata.org/" target="_blank" rel="noopener">Wikidata</a>. ${red || !window.ANDEMOS ? 'El estado de las estaciones viene de <a href="https://www.metro.cl/" target="_blank" rel="noopener">metro.cl</a>.' : 'Esta versión en línea no muestra las estaciones cerradas: revísalas en <a href="https://www.metro.cl/" target="_blank" rel="noopener">metro.cl</a> antes de salir. La que se instala desde <a href="https://github.com/domimoly/Andemos" target="_blank" rel="noopener">GitHub</a> sí las trae.'} Las funciones de la Cineteca, el GAM, el Normandie, el Teatro Municipal de Santiago, el Nescafé de las Artes, el San Ginés y el Teatro UC se leen solas, una vez al día, del sitio de cada uno. Las demás actividades y las entradas se revisan a mano en el sitio de cada lugar.</p></section>
        <section><h2>Antes de ir</h2><p>Muestra lugares, y solo algunos tienen sus actividades. Los horarios y precios pueden cambiar, así que confírmalos en el sitio del lugar.</p></section>
        ${enLinea ? `<section><h2>Llévalo en el celular</h2><p>Se instala como una aplicación y abre sin internet, también dentro del Metro, con la última cartelera que se leyó. ${instalar ? '<button class="mas" data-instalar>Instalar Andemos</button>' : 'En Android, abre el menú del navegador y elige «Agregar a la pantalla principal». En iPhone, toca Compartir y después «Agregar a inicio».'}</p></section>` : ''}
      </div>
      <p class="aparte">Proyecto personal independiente. No es un sitio de Metro de Santiago ni tiene relación con la empresa.</p>
    </div>`;
}
