let quiero = recordar('andemos-quiero') ?? [];

const claveDe = (l, a) => a ? `${l.id}|${a.titulo}` : l.id;
const quiereIr = l => quiero.some(q => q.split('|')[0] === l.id);

function botonGuardar(l, a, texto) {
  const si = quiero.includes(claveDe(l, a));
  return `<button class="guarda" data-guarda="${esc(claveDe(l, a))}" aria-pressed="${si}" ${texto ? '' : `aria-label="Guardar ${esc(a?.titulo ?? l.nombre)} en Quiero ir" title="Quiero ir"`}>${MARCADOR}${texto ? `<span>${si ? 'Guardado' : 'Quiero ir'}</span>` : ''}</button>`;
}

function guardar(clave) {
  const antes = quiero.length;
  quiero = quiero.includes(clave) ? quiero.filter(q => q !== clave) : [...quiero, clave];
  anotar('andemos-quiero', quiero);
  document.querySelectorAll(`[data-guarda="${CSS.escape(clave)}"]`).forEach(b => {
    b.setAttribute('aria-pressed', quiero.includes(clave));
    const s = b.querySelector('span');
    if (s) s.textContent = quiero.includes(clave) ? 'Guardado' : 'Quiero ir';
  });
  if (vista.seccion !== 'lugares') return;
  if (!antes || !quiero.length) { filtro.con.delete('quiero'); verLugares(); } else pintarTabla();
}

function porWhatsapp(l, a, cuandoEs, texto) {
  const c = l.cerca, e = c && estaciones[c.estacion];
  const lineasDe = [
    a?.titulo ?? l.nombre,
    [a && l.nombre, e && `a ${c.min} min caminando de la estación ${e.nombre} (${e.lineas.join(' y ')})`].filter(Boolean).join(', '),
    cuandoEs, a?.precio ?? (l.gratis === 1 ? 'Entrada gratis' : l.precio), a?.enlace ?? l.web ?? `https://www.google.com/maps/search/?api=1&query=${l.lat},${l.lon}`];
  const url = `https://wa.me/?text=${encodeURIComponent(lineasDe.filter(Boolean).map(x => x.startsWith('http') ? x : x[0].toUpperCase() + x.slice(1)).join('\n'))}`;
  return `<a class="${texto ? '' : 'solo'}" href="${esc(url)}" target="_blank" rel="noopener" ${texto ? '' : `aria-label="Enviar ${esc(a?.titulo ?? l.nombre)} por WhatsApp" title="Enviar por WhatsApp"`}><i class="de-whatsapp"></i>${texto ?? ''}</a>`;
}
