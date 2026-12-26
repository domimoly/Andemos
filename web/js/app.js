const SECCIONES = { lugares: verLugares, datos: verDatos, acerca: verAcerca, ...BUZON && { colabora: verColabora } };
const enLinea = !!window.ANDEMOS && !window.ANDEMOS.estado;
let porMarcar = null, pintada = null, instalar = null;

addEventListener('beforeinstallprompt', ev => { instalar = ev; });
if (enLinea && location.protocol !== 'file:') navigator.serviceWorker?.register('sw.js');

function irA(destino, lugar) {
  if (lugar) porMarcar = lugar;
  location.hash = '/' + destino;
}

function leerRuta() {
  try { return decodeURIComponent(location.hash.slice(1)); } catch { return ''; }
}

function abrirRuta() {
  const [ruta, lugar] = leerRuta().split('~'), [seccion, id, hasta] = ruta.split('/').filter(Boolean);
  if (Object.hasOwn(lugares, lugar)) abrirFicha(lugar);
  else ficha.close();
  if (ruta === pintada) return;
  pintada = ruta;
  document.querySelectorAll('.marcado').forEach(x => x.classList.remove('marcado'));
  const antes = vista;
  vista = { seccion: Object.hasOwn(SECCIONES, seccion) || ['hoy', 'trayecto'].includes(seccion) ? seccion : 'mapa' };
  if (seccion === 'estacion' && Object.hasOwn(estaciones, id)) vista.estacion = id;
  if (seccion === 'linea' && Object.hasOwn(lineas, id)) vista.linea = id;
  if (antes.estacion !== vista.estacion || antes.linea !== vista.linea) tipo = null;

  const enMapa = !SECCIONES[vista.seccion];
  $('#vista-mapa').hidden = !enMapa;
  pagina.hidden = enMapa;
  document.querySelectorAll('.menu a').forEach(a => a.dataset.seccion === vista.seccion ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
  $('#detalle').hidden = true;
  titular();
  if (!enMapa) {
    SECCIONES[vista.seccion]();
    pagina.scrollTop = 0;
    return;
  }

  panel.hidden = !vista.estacion && !vista.linea && !enPlan();
  panel.classList.toggle('de-hoy', vista.seccion === 'hoy');
  $('#vista-mapa').classList.toggle('con-panel', !panel.hidden);
  $('#vista-mapa').classList.toggle('en-hoy', enPlan());
  agrandar(false);
  document.querySelectorAll('#elegir button').forEach(b => b.setAttribute('aria-pressed', (b.dataset.ir.split('/')[1] ?? '') === (vista.linea ?? (panel.hidden ? '' : null))));
  const buscado = porMarcar && estaciones[vista.estacion]?.cerca.find(c => c[0] === porMarcar);
  if (buscado?.[2] > minutos) minutos = 15;
  if (vista.estacion) verEstacion();
  if (vista.linea) verLinea();
  if (vista.seccion === 'hoy') verHoy();
  if (vista.seccion === 'trayecto') verTrayecto(id, hasta);
  if (panel.hidden) { panel.innerHTML = ''; contarIdeas(); pintarMia(); }
  panel.scrollTop = 0;
  verMapa();
  if (porMarcar) { const id = porMarcar; porMarcar = null; setTimeout(() => marcar(id, true), 80); }
}

function titular() {
  const lugar = estaciones[vista.estacion] ?? lineas[vista.linea], seccion = $('.menu [aria-current]')?.textContent;
  document.title = lugar ? `${lugar.nombre} | Andemos` : vista.seccion === 'mapa' ? 'Andemos' : vista.seccion === 'acerca' ? 'Acerca de Andemos' : `${seccion} | Andemos`;
}

function contarIdeas() {
  const contar = f => Object.values(sugerir(f, '', false)).flat().length, n = contar(hoy()), m = n < POCAS ? contar(sumar(hoy(), 1)) : 0;
  $('#ideas').textContent = !m ? plural(n, 'idea', 'ideas') : n ? `${n} hoy, ${m} mañana` : `${m} para mañana`;
}

function textoRed() {
  if (!red?.consultado) return ['nada', 'Sin datos de la red', '', 'Sin datos'];
  const cuando = red.fijo ? `${dia(red.consultado)}, ${hora(red.consultado)}` : hora(red.consultado);
  if (deNoche(red.consultado)) return ['nada', 'Metro fuera de horario', cuando, 'Metro cerrado'];
  const n = new Set(red.cerradas.map(c => c.estacion)).size;
  return n ? ['mal', plural(n, 'estación cerrada', 'estaciones cerradas'), cuando, plural(n, 'cerrada', 'cerradas')] : ['', 'Toda la red abierta', cuando, 'Red abierta'];
}

function pintarRed() {
  const [clase, texto, cuando, corto] = textoRed();
  $('#red').className = 'red ' + clase;
  $('#red span').innerHTML = `<em class="largo">${texto}${cuando && `, ${cuando}`}</em><em class="corto">${corto}</em>`;
  const cerradas = red?.cerradas ?? [];
  $('#detalle').innerHTML = `
    ${cerradas.length ? `<ul>${cerradas.map(c => `<li><button data-ir="estacion/${c.estacion}">${insignia(c.linea)}<span>${esc(estaciones[c.estacion]?.nombre ?? c.estacion)}<small>Desde las ${hora(c.desde)}</small></span></button></li>`).join('')}</ul>` : ''}
    <p>${red?.fijo ? 'Esta copia guarda el estado de ese momento y no se actualiza.' : red?.consultado ? 'Viene de metro.cl y se consulta cada 2 minutos.' : 'metro.cl todavía no responde. Se vuelve a intentar solo.'}</p>`;
  Object.keys(estaciones).forEach(id => marcas[id].getElement()?.classList.toggle('cerrada', cerrada(id)));
  if (vista.estacion || vista.linea) pintarEstado();
  if (vista.seccion === 'hoy') pintarPlan();
  if (vista.seccion === 'trayecto') pintarTrayecto();
  verPuntos();
  pintarHistorial();
}

function buscador() {
  const entrada = $('#busca'), caja = $('#sugerencias');
  let lista = [], activa = 0;
  const elegir = x => {
    if (!x) return;
    entrada.value = '';
    pintar();
    entrada.blur();
    buscada = x.actividad ?? null;
    desdeAqui = false;
    irA(`estacion/${x.estacion}${x.actividad ? `~${x.lugar}` : ''}`, x.lugar);
  };
  const pintar = () => {
    const q = plano(entrada.value.trim());
    caja.hidden = !q;
    entrada.setAttribute('aria-expanded', !!q);
    if (!q) return;
    const orden = (a, b) => plano(b.nombre).startsWith(q) - plano(a.nombre).startsWith(q);
    const deEstacion = Object.values(estaciones).filter(e => plano(e.nombre).includes(q)).sort(orden).slice(0, 5)
      .map(e => ({ estacion: e.id, texto: e.nombre, sub: `${e.lineas.join(' y ')}, con ${plural(e.cerca.length, 'lugar', 'lugares')} cerca`, c: lineas[e.lineas[0]].color }));
    const deLugar = Object.values(lugares).filter(l => l.cerca && plano(l.nombre).includes(q)).sort((a, b) => orden(a, b) || !!b.wiki - !!a.wiki).slice(0, 5)
      .map(l => ({ estacion: l.cerca.estacion, lugar: l.id, texto: l.nombre, sub: `A ${l.cerca.min} min de ${estaciones[l.cerca.estacion].nombre}`, c: lineas[estaciones[l.cerca.estacion].lineas[0]].color }));
    const deActividad = q.length < 3 ? [] : Object.values(lugares).filter(l => l.cerca).flatMap(l => calzan(l, q).map(a => ({ estacion: l.cerca.estacion, lugar: l.id, actividad: a.titulo, texto: a.titulo, sub: `${l.nombre}. ${cuando(a)}`, c: lineas[estaciones[l.cerca.estacion].lineas[0]].color }))).slice(0, 5);
    lista = [...deEstacion, ...deLugar, ...deActividad];
    activa = Math.min(activa, Math.max(0, lista.length - 1));
    caja.innerHTML = lista.map((x, i) => `<button data-i="${i}" class="${i === activa ? 'activa' : ''}"><i class="punto" style="--c:${x.c}"></i><span>${esc(x.texto)}<small>${esc(x.sub)}</small></span></button>`).join('')
      || '<p>No encontré estaciones, lugares ni actividades con ese nombre.</p>';
  };
  entrada.addEventListener('input', () => { activa = 0; pintar(); });
  entrada.addEventListener('keydown', ev => {
    if (ev.key === 'ArrowDown' || ev.key === 'ArrowUp') { ev.preventDefault(); activa = (activa + (ev.key === 'ArrowDown' ? 1 : -1) + lista.length) % (lista.length || 1); pintar(); }
    if (ev.key === 'Enter') elegir(lista[activa]);
    if (ev.key === 'Escape') { entrada.value = ''; pintar(); }
  });
  caja.addEventListener('click', ev => { const b = ev.target.closest('[data-i]'); if (b) elegir(lista[b.dataset.i]); });

  const ubicar = $('#ubicar');
  ubicar.hidden = !!red?.fijo || !navigator.geolocation;
  ubicar.addEventListener('click', () => {
    ubicar.textContent = 'Buscando…';
    ubicarme().then(aqui => {
      ubicar.textContent = 'Usar mi ubicación';
      irA(`estacion/${laMasCercana(aqui, () => true).id}`);
    }, () => { ubicar.textContent = 'No pude obtener tu ubicación'; });
  });
}

function agrandar(si) {  // en el celular el mapa parte chico para dejar ver la lista
  $('#vista-mapa').classList.toggle('mapa-grande', si);
  $('#agrandar').setAttribute('aria-pressed', si);
  $('#agrandar').ariaLabel = si ? 'Achicar el mapa' : 'Agrandar el mapa';
}
$('#agrandar').addEventListener('click', () => { agrandar(!$('#vista-mapa').classList.contains('mapa-grande')); verMapa(); });

document.addEventListener('click', ev => {
  const b = ev.target.closest('[data-ir]'), a = ev.target.closest('a[href^="#"]'), detalle = $('#detalle');
  if (a) { ev.preventDefault(); location.hash = a.getAttribute('href').slice(1); }
  if (b) { desdeAqui = false; irA(b.dataset.ir, b.dataset.marca); }
  const f = ev.target.closest('[data-ver]');
  if (f) { desdeAqui = true; buscada = f.dataset.actividad || null; location.hash = `${location.hash.slice(1).split('~')[0] || '/'}~${f.dataset.ver}`; }
  const g = ev.target.closest('[data-guarda]');
  if (g) guardar(g.dataset.guarda);
  if (ev.target.closest('[data-instalar]')) instalar.prompt();
  ev.target.closest('[data-otras]')?.parentElement.classList.add('todas');
  if (ev.target.closest('#red')) detalle.hidden = !detalle.hidden;
  else if (!ev.target.closest('#detalle') || b) detalle.hidden = true;
  $('#red').setAttribute('aria-expanded', !detalle.hidden);
});

function avisarSinRed() {
  $('#franja button').addEventListener('click', () => {
    $('#franja').hidden = true;
    anotar('andemos-aviso', 1);
    mapa.invalidateSize({ pan: false });
  });
}

async function iniciar() {
  const fijo = window.ANDEMOS;
  const pide = async u => { const r = await fetch(u); if (!r.ok) throw Error(u); return r.json(); };
  const [datos, fondo] = fijo ? [fijo.datos, fijo.mapa] : await Promise.all([pide('api/datos'), pide('mapa.json')]);
  preparar(datos);
  if (fijo?.estado) red = { ...fijo.estado, fijo: true };
  if (enLinea) avisarSinRed();
  $('[data-seccion=colabora]').hidden = !BUZON;
  $('#elegir').innerHTML = '<button data-ir="">Toda la red</button>' + datos.lineas.map(l => `<button class="insignia" data-ir="linea/${l.id}" aria-label="${l.nombre}" style="${tinte(l.id)}">${l.id}</button>`).join('');
  dibujar(datos, fondo);
  ponerMia(estaciones[salida] ? salida : null);
  $('#espera').remove();
  buscador();
  addEventListener('hashchange', abrirRuta);
  abrirRuta();
  pintarRed();
  if (!fijo) {
    const leer = async () => {
      try { red = await pide('api/estado'); } catch { red = red && { ...red, consultado: null }; }
      pintarRed();
    };
    await leer();
    setInterval(leer, 60000);
    if (!red?.consultado) setTimeout(leer, 5000);
  }
  const calles = fijo?.calles ?? await pide('calles.json').catch(() => null);  // si no llegan, el mapa sirve igual
  if (calles) dibujarCalles(calles);
}

iniciar().catch(e => {
  console.error(e);
  ($('#espera') ?? pagina).textContent = 'No se pudieron cargar los datos. Recarga la página.';
});
