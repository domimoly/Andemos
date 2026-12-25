const panel = $('#panel');
let lineaActiva = null;

const tira = (l, aqui) => `<nav class="tira" data-flechas aria-label="Estaciones de la ${esc(l.nombre)}"><ol>${l.estaciones.map(id =>
  `<li><button data-ir="estacion/${id}" data-tira="${id}" ${id === aqui ? 'aria-current="true"' : ''}><i></i>${esc(estaciones[id].nombre)}</button></li>`).join('')}</ol></nav>`;

function ponerFlechas() {
  panel.querySelectorAll('[data-flechas]').forEach(caja => {
    const marco = document.createElement('div');
    marco.className = 'marco';
    caja.replaceWith(marco);
    const [atras, adelante] = [[-1, 'anteriores', 'M14.5 5.5 8 12l6.5 6.5'], [1, 'siguientes', 'M9.5 5.5 16 12l-6.5 6.5']].map(([sentido, cuales, d]) => {
      const b = Object.assign(document.createElement('button'), { className: `flecha ${cuales}`, ariaLabel: `Ver ${cuales}`, innerHTML: trazo(`<path d="${d}"/>`) });
      b.addEventListener('click', () => caja.scrollBy({ left: sentido * caja.clientWidth * .75, behavior: quieto() ? 'auto' : 'smooth' }));
      return b;
    });
    marco.append(atras, caja, adelante);
    const ver = () => {
      atras.hidden = caja.scrollLeft < 4;
      adelante.hidden = caja.scrollLeft > caja.scrollWidth - caja.clientWidth - 4;
    };
    caja.addEventListener('scroll', ver);
    new ResizeObserver(ver).observe(caja);
    ver();
  });
}

const aPie = () => `<div class="minutos largo" role="group" aria-label="Tiempo caminando">${[5, 10, 15].map(m => `<button data-min="${m}">${m} min</button>`).join('')}</div>
  <select class="corto a-pie" aria-label="Tiempo caminando">${[5, 10, 15].map(m => `<option value="${m}" ${m === minutos ? 'selected' : ''}>${m} min</option>`).join('')}</select>`;
const filtros = (antes = '') => `<div class="filtros">${antes}
  ${aPie()}
  <div class="tipos" data-flechas role="group" aria-label="Tipo de lugar"></div>
</div>`;

function pintarCabeza(l) {
  const raiz = document.documentElement.style;
  raiz.setProperty('--linea', l.color);
  raiz.setProperty('--sobre', sobre(l.color));
}

function verEstacion() {
  const e = estaciones[vista.estacion];
  if (!e.lineas.includes(lineaActiva)) lineaActiva = e.lineas[0];
  const l = lineas[lineaActiva], varias = e.lineas.length > 1;
  pintarCabeza(l);
  panel.innerHTML = `
    <header class="cabeza">
      <button class="volver" data-ir="linea/${l.id}"><span aria-hidden="true">←</span> Ver toda la ${esc(l.nombre.toLowerCase())}</button>
      <h2>${esc(e.nombre)}</h2>
      <div class="lineas">${e.lineas.map(x => varias ? `<button class="insignia" data-linea="${x}" aria-pressed="${x === lineaActiva}" aria-label="Ver las estaciones de la ${lineas[x].nombre}" style="${tinte(x)}">${x}</button>` : insignia(x)).join('')}<button class="mia" data-mia="${e.id}" aria-pressed="${salida === e.id}" title="Mi estación">${CASA}<span>Mi estación</span></button><span class="estado" id="estado"></span></div>
    </header>
    ${tira(l, e.id)}
    <div id="aviso"></div>
    ${e.cerca.length ? filtros() : ''}
    <ul id="lista"></ul>`;
  ponerFlechas();
  centrarTira();
  pintarEstado();
  pintarLista();
}

function verLinea() {
  const l = lineas[vista.linea], [desde, hasta] = [l.estaciones[0], l.estaciones.at(-1)].map(id => estaciones[id].nombre);
  const primera = porCercania && miPunto() && cercaDe(l.estaciones, miPunto())[0];
  lineaActiva = l.id;
  pintarCabeza(l);
  panel.innerHTML = `
    <header class="cabeza">
      <button class="volver" data-ir=""><span aria-hidden="true">←</span> Toda la red</button>
      <h2>${esc(l.nombre)}</h2>
      <p>${esc(desde)} a ${esc(hasta)}, ${l.estaciones.length} estaciones</p>
    </header>
    ${tira(l, primera)}
    ${filtros(`<div class="orden" role="group" aria-label="Orden de las estaciones"><button data-orden="" aria-pressed="${!primera}">En orden</button><button data-orden="cerca" aria-pressed="${!!primera}">${!yo && salida ? 'Cerca de mi estación' : 'Cerca de mí'}</button></div>`)}
    <ul id="lista"></ul>`;
  ponerFlechas();
  if (primera) centrarTira();
  pintarEstado();
  pintarLista();
}

function centrarTira() {
  const aqui = $('.tira [aria-current]').parentElement, caja = $('.tira');
  caja.scrollLeft = aqui.offsetLeft - caja.clientWidth / 2 + aqui.offsetWidth / 2;
}

async function ordenar(cerca) {
  porCercania = !!cerca;
  const boton = $('[data-orden=cerca]');
  if (cerca && !miPunto()) {
    boton.textContent = 'Buscando…';
    if (red?.fijo || !navigator.geolocation || !await ubicarme().catch(() => null)) {
      if (!boton.isConnected) return;
      boton.parentElement.outerHTML = `<div class="acotar sin-ubicacion" role="status"><p>No pude obtener tu ubicación. Elige una estación:</p>${elegirEstacion('cerca-de', 'Mi estación')}</div>`;
      $('#cerca-de').focus();
      return $('#cerca-de').addEventListener('input', ev => { ponerMia(ev.target.value); verLinea(); });
    }
    if (!boton.isConnected) return;
  }
  verLinea();
  $(`[data-orden="${cerca}"]`).focus();
}

function pintarEstado() {
  document.querySelectorAll('[data-tira]').forEach(b => b.classList.toggle('cerrada', !!cierre(b.dataset.tira, lineaActiva)));
  if (!vista.estacion) return;
  const e = estaciones[vista.estacion], c = e.lineas.map(l => cierre(e.id, l)).filter(Boolean), todas = c.length === e.lineas.length;
  const s = $('#estado'), noche = red?.consultado && deNoche(red.consultado);
  s.className = 'estado' + (c.length ? ' cerrada' : '');
  s.textContent = !red?.consultado ? 'Estado desconocido' : noche ? 'Fuera de horario' : !c.length ? 'Abierta' : todas ? 'Cerrada' : `Cerrada en ${c.map(x => x.linea).join(' y ')}`;
  let aviso = '';
  if (todas && !noche) {
    const otra = laMasCercana(e, x => x.id !== e.id && !cerrada(x.id));
    aviso = `<div class="aviso">${esc(c[0].detalle || 'Estación cerrada')}, desde las ${hora(c[0].desde)}. La abierta más cercana es <button data-ir="estacion/${otra.id}">${esc(otra.nombre)}</button>.</div>`;
  }
  $('#aviso').innerHTML = aviso;
}

function fila({ lugar, estacion, min }, extra = '') {
  const l = lugares[lugar];
  return `<li class="lugar" data-lugar="${esc(lugar)}">
    <p class="min">${min}<small>min</small></p>
    <div><h3><button data-ver="${esc(lugar)}">${esc(l.nombre)}</button>${botonGuardar(l)}</h3>
      <p class="dato">${icono(l.tipo)}<span>${TIPOS[l.tipo][1]}${l.direccion ? `<em class="largo">, ${esc(l.direccion)}</em>` : ''}</span></p>
      ${etiquetas(l)}${extra}
      <p class="enlaces">${comoLlegar(l, estaciones[estacion])}<button class="mas largo" data-ver="${esc(lugar)}">Ver ficha</button></p></div></li>`;
}

function pintarLista() {
  const e = estaciones[vista.estacion], l = lineas[vista.linea];
  const cerca = e ? e.cerca.map(([lugar, metros, min]) => ({ lugar, estacion: e.id, metros, min })) : lugaresDeLinea(l.id);
  const dentro = cerca.filter(c => c.min <= minutos);
  if (e) dentro.sort((a, b) => a.min - b.min || !!lugares[b.lugar].wiki - !!lugares[a.lugar].wiki || a.metros - b.metros);
  if (!dentro.some(c => lugares[c.lugar].tipo === tipo)) tipo = null;
  const visibles = dentro.filter(c => !tipo || lugares[c.lugar].tipo === tipo);
  const conDatos = visibles.filter(c => sabemos(lugares[c.lugar])), resto = conDatos.length ? visibles.length - conDatos.length : 0;
  const aLaVista = resto && !todos ? conDatos : visibles;
  const verResto = resto ? `<li class="resto"><button data-todos>${todos ? 'Mostrar solo los que tienen información' : `Ver ${resto} más, de los que solo sabemos dónde están`}</button></li>` : '';

  document.querySelectorAll('[data-min]').forEach(b => b.setAttribute('aria-pressed', +b.dataset.min === minutos));
  const cuenta = {};
  dentro.forEach(c => { const t = lugares[c.lugar].tipo; cuenta[t] = (cuenta[t] || 0) + 1; });
  const tipos = $('.tipos');
  if (tipos) tipos.innerHTML = `<button data-tipo="" aria-pressed="${!tipo}">Todos ${dentro.length}</button>` + Object.keys(TIPOS).filter(t => cuenta[t]).map(t =>
    `<button data-tipo="${t}" aria-pressed="${tipo === t}">${icono(t)}${TIPOS[t][0]} ${cuenta[t]}</button>`).join('');

  tipos?.dispatchEvent(new Event('scroll'));
  panel.querySelectorAll('[data-tira]').forEach(b => { b.firstChild.textContent = cuantos(b.dataset.tira); });

  if (e) {
    $('#lista').innerHTML = aLaVista.map(c => fila(c)).join('') + verResto || vacio(e);
    ponerRadio(e);
    ponerPines(aLaVista.map(c => c.lugar));
    ajustar();
  } else {
    const porEstacion = Object.groupBy(aLaVista, c => c.estacion);
    const punto = porCercania && miPunto(), orden = punto ? cercaDe(l.estaciones, punto) : l.estaciones;
    $('#lista').innerHTML = orden.filter(id => porEstacion[id]).map(id => `
      <li class="grupo"><button data-ir="estacion/${id}">${esc(estaciones[id].nombre)}</button><span>${!punto ? porEstacion[id].length : id === salida && !yo ? 'Tu estación' : aCuanto(distancia(punto, estaciones[id]))}</span></li>
      ${porEstacion[id].map(c => fila(c)).join('')}`).join('') + verResto || '<li class="vacio"><b>Nada con esos filtros.</b><button data-min="15">Ver hasta 15 minutos</button></li>';
    deLaLinea = aLaVista.map(c => c.lugar);
    ajustar();
  }
}

function vacio(e) {
  if (e.cerca.length) return `<li class="vacio"><b>Nada a ${minutos} minutos.</b><button data-min="15">Ver hasta 15 minutos</button></li>`;
  const otra = laMasCercana(e, x => x.cerca.length);
  return `<li class="vacio"><b>No hay lugares culturales registrados a 15 minutos caminando.</b><span>La estación más cercana que sí tiene es ${esc(otra.nombre)}, con ${otra.cerca.length}.</span><button data-ir="estacion/${otra.id}">Ir a ${esc(otra.nombre)}</button></li>`;
}

function marcar(id, mover) {
  if (mover && !panel.querySelector(`[data-lugar="${CSS.escape(id)}"]`) && (vista.estacion || vista.linea) && !todos) { todos = true; pintarLista(); }
  document.querySelectorAll('.marcado').forEach(x => x.classList.remove('marcado'));
  document.querySelectorAll(`[data-punto~="${CSS.escape(id)}"]`).forEach(x => x.classList.add('marcado'));
  if (vista.linea) puntos[id].bringToFront();
  const f = panel.querySelector(`[data-lugar="${CSS.escape(id)}"]`);
  f?.classList.add('marcado');
  if (mover) f?.scrollIntoView({ block: 'center', behavior: quieto() ? 'auto' : 'smooth' });
}

panel.addEventListener('click', ev => {
  const b = ev.target.closest('button');
  if (!b) return;
  if (b.dataset.linea) { lineaActiva = b.dataset.linea; verEstacion(); }
  if (b.dataset.min) cambiarMinutos(+b.dataset.min);
  if (b.dataset.orden !== undefined) ordenar(b.dataset.orden);
  if (b.dataset.mia) ponerMia(b.dataset.mia === salida ? null : b.dataset.mia);
  if (b.dataset.todos !== undefined) { todos = !todos; pintarLista(); }
  if (b.dataset.tipo !== undefined) { tipo = b.dataset.tipo || null; pintarLista(); }
});
panel.addEventListener('input', ev => { if (ev.target.matches('.a-pie')) cambiarMinutos(+ev.target.value); });
function cambiarMinutos(n) {
  minutos = n;
  const corto = panel.querySelector('.a-pie');
  if (corto) corto.value = n;
  if (vista.seccion === 'trayecto') return pintarTrayecto();
  pintarLista();
  if (vista.estacion) encuadrarEstacion();
}
panel.addEventListener('mouseover', ev => { const f = ev.target.closest('[data-lugar]'); if (f && !f.classList.contains('marcado')) marcar(f.dataset.lugar); });
