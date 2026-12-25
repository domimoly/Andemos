// La clave de Web3Forms, que manda cada solicitud al correo. Es pública. Sin ella la sección no se muestra.
const BUZON = '191330a5-d285-42aa-bc51-615405526d30';
const CORREO = 'contacto.andemos@gmail.com';
const LARGOS = { nombre: 90, direccion: 150, cuentan: 1200, contacto: 120 };

const esCorreo = t => /^\S+@\S+\.\S+$/.test(t);

function revisarPedido(p) {  // lo que falta, en el orden de la página
  return [
    p.nombre.length < 2 && ['nombre', 'Escribe el nombre del lugar.'],
    p.direccion.length < 4 && ['direccion', 'Escribe la dirección. Por ejemplo: Agustinas 1025, Santiago.'],
    p.cuentan.length < 4 && ['cuentan', 'Cuéntanos algo del lugar, aunque sea una frase.'],
    !esCorreo(p.contacto) && p.contacto.replace(/\D/g, '').length < 8 && ['contacto', 'Escribe tu correo o tu teléfono completo.'],
  ].filter(Boolean);
}

const yaEsta = nombre => Object.values(lugares).find(l => plano(l.nombre) === plano(nombre));

const carta = p => ({
  access_key: BUZON, subject: `Andemos: sumar ${p.nombre}`, from_name: 'Andemos', ...esCorreo(p.contacto) && { replyto: p.contacto },
  lugar: p.nombre, direccion: p.direccion, cuentan: p.cuentan, contacto: p.contacto,
  mapa: `https://www.openstreetmap.org/search?${new URLSearchParams({ query: p.direccion })}`,
});

const todasLasLineas = () => `<div class="combinacion" aria-hidden="true">${Object.keys(lineas).map(l => `<i class="${l}" style="${tinte(l)}"></i>`).join('')}</div>`;

const porCorreo = p => `mailto:${CORREO}?subject=${encodeURIComponent(`Sumar ${p.nombre}`)}&body=${encodeURIComponent(
  `Lugar: ${p.nombre}\nDirección: ${p.direccion}\n\n${p.cuentan}\n\nContacto: ${p.contacto}`)}`;

function verColabora() {
  const pregunta = (id, titulo, ayuda, control = 'input', mas = '', abajo = '') => `<div class="campo"><label for="p-${id}">${titulo}</label><small id="a-${id}">${ayuda}</small>
    <${control} id="p-${id}" name="${id}" maxlength="${LARGOS[id]}" aria-describedby="f-${id} a-${id}" ${mas}>${control === 'textarea' ? '</textarea>' : ''}<p class="falla" id="f-${id}"></p>${abajo}</div>`;
  pagina.innerHTML = `
    <div class="ancho">
      <h1>¿Falta un lugar? Súmalo</h1>
      <p class="entrada">Si conoces o trabajas en un museo, teatro, galería o centro cultural de Santiago que no está en el mapa, cuéntanos. Son cuatro preguntas.</p>
      ${todasLasLineas()}
      <form class="pedir" id="pedir" novalidate>
        ${pregunta('nombre', '¿Cómo se llama el lugar?', 'Por ejemplo: Museo del Sonido', 'input', 'autocomplete="organization"', '<p id="ya-esta" role="status"></p>')}
        ${pregunta('direccion', '¿Cuál es la dirección?', 'Calle, número y comuna', 'input', 'autocomplete="street-address"')}
        ${pregunta('cuentan', 'Cuéntanos del lugar', 'Qué hacen, qué días y a qué hora abren, y si se paga entrada', 'textarea', 'rows="5"')}
        ${pregunta('contacto', '¿Cómo te contactamos?', 'Tu correo o tu teléfono, lo que prefieras. No se publica.', 'input', 'autocomplete="email"')}
        <input name="apodo" class="oculto" tabindex="-1" autocomplete="off" aria-hidden="true">
        <div class="campo"><button class="enviar">Enviar</button><p id="resultado" role="status"></p></div>
        <small>Revisamos cada solicitud antes de publicarla. Nos llega por correo a través de Web3Forms, y tu contacto solo se usa para confirmar los datos.</small>
      </form>
      ${pie()}
    </div>`;
  $('#pedir').addEventListener('submit', enviarPedido);
  $('#p-nombre').addEventListener('change', ev => {
    const l = yaEsta(ev.target.value.trim());
    $('#ya-esta').innerHTML = l ? `Ese lugar ya está en Andemos. <button type="button" class="mas" data-ver="${esc(l.id)}">Ver ${esc(l.nombre)}</button>` : '';
  });
}

async function enviarPedido(ev) {
  ev.preventDefault();
  const p = Object.fromEntries([...new FormData(ev.target)].map(([k, v]) => [k, v.trim()])), boton = $('.enviar'), resultado = $('#resultado'), faltas = revisarPedido(p);
  for (const id in LARGOS) {
    const falta = faltas.find(f => f[0] === id);
    $(`#f-${id}`).textContent = falta?.[1] ?? '';
    $(`#p-${id}`).setAttribute('aria-invalid', !!falta);
  }
  if (faltas.length) return $(`#p-${faltas[0][0]}`).focus();
  boton.disabled = true;
  resultado.textContent = 'Enviando…';
  try {
    if (!p.apodo) await mandar(carta(p));
    $('#pedir').innerHTML = '<p class="gracias" tabindex="-1"><b>¡Listo! Recibimos tu solicitud.</b> Te contactaremos si falta algo.</p>';
    $('.gracias').focus();
  } catch (e) {
    boton.disabled = false;
    resultado.innerHTML = `${e.message === '400' ? 'El filtro contra el spam no dejó pasar el mensaje. Cambia un poco el texto y prueba otra vez' : 'No se pudo enviar. Revisa tu conexión a internet y prueba otra vez'},
      o <a href="${esc(porCorreo(p))}">mándalo por correo</a>. Lo que escribiste sigue aquí.`;
  }
}

async function mandar(datos) {
  const r = await fetch('https://api.web3forms.com/submit', { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body: JSON.stringify(datos) });
  if (!r.ok) throw new Error(r.status);
}
