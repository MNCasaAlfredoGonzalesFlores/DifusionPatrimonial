// Idioma de las páginas de audios: inglés (en) o español (es).
// Para cambiar el idioma con el que se abre la página por primera vez, cambie 'en' por 'es' abajo.
const IDIOMA_POR_DEFECTO = 'en';
const IDIOMAS = ['en', 'es'];

function idiomaActual() {
  const p = new URLSearchParams(location.search).get('lang');
  if (IDIOMAS.includes(p)) { try { localStorage.setItem('idioma', p); } catch (e) {} return p; }
  try { const g = localStorage.getItem('idioma'); if (IDIOMAS.includes(g)) return g; } catch (e) {}
  return IDIOMA_POR_DEFECTO;
}

function conIdioma(url, lang) { return url + (url.includes('?') ? '&' : '?') + 'lang=' + lang; }

function selectorIdioma(lang, alCambiar) {
  const caja = document.createElement('div');
  caja.className = 'idiomas';
  caja.setAttribute('role', 'group');
  caja.setAttribute('aria-label', 'Language / Idioma');
  for (const cod of IDIOMAS) {
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = cod.toUpperCase();
    b.setAttribute('aria-pressed', String(cod === lang));
    if (cod === lang) b.className = 'activo';
    b.addEventListener('click', () => {
      try { localStorage.setItem('idioma', cod); } catch (e) {}
      const u = new URL(location.href); u.searchParams.set('lang', cod);
      history.replaceState(null, '', u);
      alCambiar(cod);
    });
    caja.append(b);
  }
  return caja;
}
