const NORMAL = { texto: 0, claro: false, contraste: false, lectura: false };
const ajustes = $('#ajustes'), raiz = document.documentElement;
let guardado = leerGusto(), gusto = { ...guardado };

function leerGusto() {
  try { return { ...NORMAL, ...JSON.parse(localStorage.getItem('andemos') ?? '{}') }; } catch { return { ...NORMAL }; }
}

const escala = () => [1, 1.15, 1.3][gusto.texto];

function aplicarGusto() {
  raiz.style.fontSize = `${16 * escala()}px`;
  raiz.dataset.fondo = gusto.claro ? 'claro' : 'negro';
  raiz.classList.toggle('contraste', gusto.contraste);
  raiz.classList.toggle('lectura', gusto.lectura);
  if (!mapa) return;
  repintar();
  mapa.invalidateSize({ pan: false });
  Object.values(marcas).forEach(m => { m.puesto = null; });
  ajustar();
}

function pintarAjustes() {
  const casilla = (n, titulo, detalle) => `<label><input type="checkbox" data-ajuste="${n}" ${gusto[n] ? 'checked' : ''}><span><b>${titulo}</b>${detalle}</span></label>`;
  ajustes.innerHTML = `
    <header><h2>¿Cómo quieres ver la página?</h2><button class="cerrar" data-cerrar aria-label="Cerrar">${trazo('<path d="M6 6l12 12M18 6 6 18"/>')}</button></header>
    <h3>Tamaño del texto</h3>
    <div class="tamanos">${['Normal', 'Grande', 'Muy grande'].map((t, i) => `<button data-texto="${i}" aria-pressed="${gusto.texto === i}">${t}</button>`).join('')}</div>
    ${casilla('claro', 'Fondo claro', 'Cambia el negro por blanco')}
    ${casilla('contraste', 'Más contraste', 'Letras y bordes más marcados')}
    ${casilla('lectura', 'Lectura más fácil', 'Más espacio entre letras y enlaces marcados')}
    ${'speechSynthesis' in window ? `<button class="ancho-total" data-escuchar>${speechSynthesis.speaking ? 'Detener la lectura' : 'Escuchar esta página'}</button>` : ''}
    <div class="pares"><button data-normal>Restablecer</button><button class="guardar" data-guardar>Guardar</button></div>`;
}

function escuchar() {
  if (speechSynthesis.speaking) return speechSynthesis.cancel();
  const texto = SECCIONES[vista.seccion] ? pagina.innerText : panel.hidden ? `Andemos. ${$('#red').innerText}. Elige una línea o busca una estación para saber qué lugares culturales tiene cerca.` : panel.innerText;
  speechSynthesis.speak(Object.assign(new SpeechSynthesisUtterance(texto), { lang: 'es-CL' }));
}

$('#acceso').addEventListener('click', () => { pintarAjustes(); ajustes.showModal(); });
ajustes.addEventListener('change', ev => { gusto[ev.target.dataset.ajuste] = ev.target.checked; aplicarGusto(); });
ajustes.addEventListener('close', () => { gusto = { ...guardado }; aplicarGusto(); });
ajustes.addEventListener('click', ev => {
  const b = ev.target.closest('button');
  if (ev.target === ajustes || b?.dataset.cerrar !== undefined) ajustes.close();
  if (!b) return;
  if (b.dataset.texto) { gusto.texto = +b.dataset.texto; aplicarGusto(); pintarAjustes(); }
  if (b.dataset.escuchar !== undefined) { escuchar(); pintarAjustes(); }
  if (b.dataset.normal !== undefined) gusto = { ...NORMAL };
  if (b.dataset.normal !== undefined || b.dataset.guardar !== undefined) {
    guardado = { ...gusto };
    try { localStorage.setItem('andemos', JSON.stringify(gusto)); } catch { /* en privado no se puede guardar */ }
    ajustes.close();
  }
});
aplicarGusto();
