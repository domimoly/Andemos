// Dónde se reciben las solicitudes: la dirección del formulario y el nombre que tiene ahí cada campo. Sin esto la sección no se muestra.
const BUZON = null;
const MAXIMO = { nombre: 90, direccion: 120, web: 300, resumen: 160, contacto: 120 };
const INICIALES = ['lun', 'mar', 'mié', 'jue', 'vie', 'sáb', 'dom'];
let pedido = null, dondeQueda, alfiler;

function horarioEnTexto(franjas) {  // de [{ dias: [2, 3, 4], abre: '10:00', cierra: '18:00' }] a 'mar a jue 10:00-18:00'
  return franjas.filter(f => f.dias.length && f.abre && f.cierra).map(({ dias, abre, cierra }) => {
    const n = [...dias].sort(), corridos = n.length > 2 && n.at(-1) - n[0] === n.length - 1;
    return `${corridos ? `${INICIALES[n[0] - 1]} a ${INICIALES[n.at(-1) - 1]}` : n.map(d => INICIALES[d - 1]).join(', ')} ${abre}-${cierra}`;
  }).join('; ');
}

function revisarPedido(p) {  // lo que falta o está mal, en el orden de la página
  const faltas = [];
  if (p.nombre.length < 3) faltas.push(['nombre', 'Escribe el nombre del lugar.']);
  if (!TIPOS[p.tipo]) faltas.push(['tipo', 'Elige qué tipo de lugar es.']);
  if (!p.direccion) faltas.push(['direccion', 'Escribe la calle y el número.']);
  if (p.lat === undefined) faltas.push(['donde', 'Toca el mapa para marcar dónde queda.']);
  if (p.web && !esWeb(p.web)) faltas.push(['web', 'El enlace tiene que partir con https://']);
  if (p.franjas.some(f => f.abre && f.cierra && f.cierra <= f.abre)) faltas.push(['horario', 'La hora de cierre tiene que ser después de la de apertura.']);
  if (!/^\S+@\S+\.\S+$/.test(p.contacto)) faltas.push(['contacto', 'Deja un correo para poder confirmar los datos.']);
  return faltas;
}

const yaEsta = p => Object.values(lugares).find(l => {
  const cerca = Math.hypot((l.lat - p.lat) * 111e3, (l.lon - p.lon) * 93e3);
  return cerca < 25 || cerca < 250 && plano(l.nombre) === plano(p.nombre);
});

function paradaCercana(p) {
  const e = laMasCercana(p, () => true), metros = mapa.distance([p.lat, p.lon], [e.lat, e.lon]);
  return { e, min: Math.max(1, Math.round(metros / METROS_MIN)) };
}

function verColabora() {
  pedido = { franjas: [{ dias: [], abre: '', cierra: '' }] };
  const campo = (id, titulo, control, ayuda = '') => `<div class="campo" data-campo="${id}"><label for="p-${id}">${titulo}</label>${ayuda && `<small id="a-${id}">${ayuda}</small>`}${control}<p class="falla" id="f-${id}" hidden></p></div>`;
  const texto = (id, titulo, ayuda, mas = '') => campo(id, titulo, `<input id="p-${id}" name="${id}" maxlength="${MAXIMO[id]}" ${ayuda ? `aria-describedby="a-${id}"` : ''} ${mas}>`, ayuda);
  const elegir = (id, titulo, opciones) => campo(id, titulo, `<select id="p-${id}" name="${id}">${opciones.map(([v, t]) => `<option value="${v}">${t}</option>`).join('')}</select>`);
  pagina.innerHTML = `
    <div class="ancho">
      <h1>¿Falta un lugar? Súmalo</h1>
      <p class="entrada">Si trabajas en un museo, teatro, galería o centro cultural de Santiago que no está en el mapa, o conoces uno, cuéntanos. Cada solicitud se revisa antes de publicarla.</p>
      <form class="pedir" id="pedir" novalidate>
        <fieldset><legend>El lugar</legend>
          ${texto('nombre', 'Nombre', '', 'autocomplete="organization"')}
          ${elegir('tipo', 'Tipo', [['', 'Elige uno'], ...Object.entries(TIPOS).map(([t, [, uno]]) => [t, uno])])}
          ${texto('direccion', 'Dirección', 'Calle, número y comuna', 'autocomplete="street-address"')}
          <div class="campo" data-campo="donde"><b id="t-donde">¿Dónde queda?</b><small>Toca el mapa. Puedes acercarlo y mover el punto.</small>
            <div class="donde-queda" id="donde-queda" role="application" aria-labelledby="t-donde"></div>
            <button type="button" class="mas" data-aqui>Estoy en el lugar: usar mi ubicación</button>
            <p id="cerca-de" aria-live="polite"></p><p class="falla" id="f-donde" hidden></p></div>
        </fieldset>
        <fieldset><legend>Para quien quiera ir</legend>
          ${texto('resumen', 'Descripción', 'Una frase, por ejemplo «Fotografía chilena en una casona del barrio Yungay»')}
          <div class="campo" data-campo="horario"><b>Horario</b><div id="franjas"></div><button type="button" class="mas" data-otra>Agregar otro horario</button><p class="falla" id="f-horario" hidden></p></div>
          ${elegir('entrada', 'Entrada', [['', 'No sé'], ['gratis', 'Gratis'], ['pagada', 'Pagada'], ['mixta', 'Según la actividad']])}
          ${elegir('accesible', 'Acceso en silla de ruedas', [['', 'No sé'], ['si', 'Sí'], ['parcial', 'En parte'], ['no', 'No']])}
          ${texto('web', 'Sitio web o red social', '', 'type="url" inputmode="url" placeholder="https://"')}
        </fieldset>
        <fieldset><legend>Tú</legend>
          ${texto('contacto', 'Correo', 'Solo para confirmar los datos. No se publica.', 'type="email" autocomplete="email"')}
          ${elegir('vinculo', '¿Trabajas en el lugar?', [['no', 'No, solo lo conozco'], ['si', 'Sí']])}
          <input name="apodo" class="oculto" tabindex="-1" autocomplete="off" aria-hidden="true">
        </fieldset>
        <button class="enviar">Enviar solicitud</button>
        <p id="resultado" role="status"></p>
      </form>
      ${pie()}
    </div>`;
  pintarFranjas();
  ponerMapaChico();
  $('#pedir').addEventListener('submit', enviarPedido);
  $('#pedir').addEventListener('click', ev => {
    const { dia: d, franja, otra, aqui } = ev.target.closest('button')?.dataset ?? {};
    if (d) {
      const { dias } = pedido.franjas[franja], i = dias.indexOf(+d);
      i < 0 ? dias.push(+d) : dias.splice(i, 1);
      ev.target.setAttribute('aria-pressed', i < 0);
    }
    if (otra !== undefined) { pedido.franjas.push({ dias: [], abre: '', cierra: '' }); pintarFranjas(); }
    if (aqui !== undefined) navigator.geolocation?.getCurrentPosition(p => clavar({ lat: p.coords.latitude, lng: p.coords.longitude }, true), () => { $('#cerca-de').textContent = 'No pude obtener tu ubicación. Toca el mapa.'; }, { timeout: 10000 });
  });
  $('#pedir').addEventListener('input', ev => { const { franja, hora: h } = ev.target.dataset; if (h) pedido.franjas[franja][h] = ev.target.value; });
}

function pintarFranjas() {
  $('#franjas').innerHTML = pedido.franjas.map((f, i) => `<div class="franja-horaria">
    <div class="dias" role="group" aria-label="Días">${INICIALES.map((d, n) => `<button type="button" data-franja="${i}" data-dia="${n + 1}" aria-pressed="${f.dias.includes(n + 1)}">${d}</button>`).join('')}</div>
    <label>Abre <input type="time" data-franja="${i}" data-hora="abre" value="${f.abre}"></label><label>Cierra <input type="time" data-franja="${i}" data-hora="cierra" value="${f.cierra}"></label></div>`).join('');
  $('[data-otra]').hidden = pedido.franjas.length > 2;
}

function ponerMapaChico() {
  dondeQueda?.remove();
  alfiler = null;
  dondeQueda = L.map('donde-queda', { zoomControl: false, minZoom: 10, maxZoom: 18, attributionControl: false }).setView([-33.447, -70.65], 12);
  L.control.zoom({ zoomInTitle: 'Acercar', zoomOutTitle: 'Alejar' }).addTo(dondeQueda);
  const calles = L.canvas({ padding: .3 }), tono = color('calle');
  for (const [f, rango] of vias) L.polyline(abrir(f, 1), { renderer: calles, color: tono, weight: rango ? 1.5 : 2.5, interactive: false }).addTo(dondeQueda);
  for (const l of Object.values(lineas)) L.polyline(l.trazo, { color: l.color, weight: 4, interactive: false }).addTo(dondeQueda);
  for (const e of Object.values(estaciones)) L.circleMarker([e.lat, e.lon], { radius: 4, className: 'est', interactive: true, bubblingMouseEvents: true }).bindTooltip(esc(e.nombre), { className: 'rotulo', direction: 'top' }).addTo(dondeQueda);
  dondeQueda.on('click', ev => clavar(ev.latlng));
}

function clavar({ lat, lng }, acercar) {
  Object.assign(pedido, { lat: +lat.toFixed(6), lon: +lng.toFixed(6) });
  alfiler ??= L.marker([lat, lng], { draggable: true, autoPan: true, title: 'El lugar', icon: L.divIcon({ className: 'alfiler', iconSize: [30, 30], iconAnchor: [15, 28], html: PIN }) }).addTo(dondeQueda).on('dragend', () => clavar(alfiler.getLatLng()));
  alfiler.setLatLng([lat, lng]);
  if (acercar) dondeQueda.setView([lat, lng], 16);
  const { e, min } = paradaCercana(pedido), igual = yaEsta({ ...pedido, nombre: $('#p-nombre').value });
  $('#cerca-de').innerHTML = `${min <= 15 ? `Queda a ${min} min caminando de ${esc(e.nombre)} (${e.lineas.join(' y ')}).` : `La estación más cercana es ${esc(e.nombre)}, a más de 15 min. Igual lo puedes enviar.`}${igual ? ` Ahí ya tenemos <button type="button" class="mas" data-ver="${esc(igual.id)}">${esc(igual.nombre)}</button>.` : ''}`;
  $('#f-donde').hidden = true;
}

async function enviarPedido(ev) {
  ev.preventDefault();
  const datos = Object.fromEntries([...new FormData(ev.target)].map(([k, v]) => [k, v.trim()])), boton = $('.enviar'), resultado = $('#resultado');
  const p = { ...datos, lat: pedido.lat, lon: pedido.lon, franjas: pedido.franjas }, faltas = revisarPedido(p);
  document.querySelectorAll('.falla').forEach(f => { f.hidden = true; });
  document.querySelectorAll('.pedir [aria-invalid]').forEach(x => x.removeAttribute('aria-invalid'));
  for (const [id, mensaje] of faltas) {
    Object.assign($(`#f-${id}`), { textContent: mensaje, hidden: false });
    $(`#p-${id}`)?.setAttribute('aria-invalid', true);
  }
  if (faltas.length) {
    resultado.textContent = `Falta revisar ${plural(faltas.length, 'dato', 'datos')}.`;
    return ($(`#p-${faltas[0][0]}`) ?? $('#donde-queda')).focus();
  }
  boton.disabled = true;
  resultado.textContent = 'Enviando…';
  try {
    if (!datos.apodo) await mandar({ ...datos, tipo: TIPOS[p.tipo][1], lat: p.lat, lon: p.lon, horario: horarioEnTexto(p.franjas) });
    $('#pedir').innerHTML = '<p class="gracias" role="status" tabindex="-1"><b>¡Gracias! Recibimos tu solicitud.</b> La revisaremos y, si todo calza, el lugar aparecerá en el mapa. Puede que te escribamos para confirmar algo.</p>';
    $('.gracias').focus();
  } catch {
    boton.disabled = false;
    resultado.textContent = 'No se pudo enviar. Revisa tu conexión y prueba otra vez: lo que escribiste sigue aquí.';
  }
}

const mandar = datos => fetch(BUZON.url, { method: 'POST', mode: 'no-cors', body: new URLSearchParams(Object.entries(BUZON.campos).map(([k, campo]) => [campo, datos[k] ?? ''])) });
