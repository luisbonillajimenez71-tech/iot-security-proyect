(() => {
  const app = document.querySelector('[data-testid="stApp"]');
  if (!app || app.dataset.socThemeBound) return;
  app.dataset.socThemeBound = 'true';

  // Streamlit 1.67 no ofrece un setter público desde una app. El adaptador
  // pulsa las opciones nativas del menú, sin acceder a React ni a sus claves.
  const storageKey = 'iot-security-center.appearance';
  const menuSelector = '[data-testid="stMainMenuButton"]';
  const groupSelector = '[data-testid="stThemeSwitcher"]';
  const modes = { light: 'Light', dark: 'Dark', system: 'System' };
  const option = mode => document.querySelector(
    `${groupSelector} [data-testid="stMainMenuItem-theme-${modes[mode]}"]`
  );
  const chrome = document.createElement('div');
  chrome.className = 'soc-header-tools';
  const control = document.createElement('div');
  control.className = 'soc-theme-switch';
  control.setAttribute('role', 'group');
  control.setAttribute('aria-label', 'Apariencia');
  const status = document.createElement('span');
  status.className = 'soc-visually-hidden';
  status.setAttribute('role', 'status');
  const provenance = document.createElement('span');
  provenance.className = 'soc-demo-persistente';
  chrome.append(control);

  function mount() {
    if (!control.childElementCount) {
      const seed = app.querySelector('[data-soc-theme-seed]');
      if (!seed) return;
      for (const [mode, label] of Object.entries({light: 'Claro', dark: 'Oscuro'})) {
        const button = document.createElement('button');
        button.type = 'button';
        button.dataset.socThemeOption = mode;
        button.setAttribute('aria-label', `Tema ${label.toLowerCase()}`);
        const icon = document.createElement('span');
        icon.className = 'soc-theme-icon';
        icon.setAttribute('aria-hidden', 'true');
        icon.style.setProperty('--theme-symbol', `url(data:image/svg+xml;base64,${seed.dataset[mode]})`);
        button.append(icon, label);
        control.append(button);
      }
      control.append(status);
      sync();
    }
    const toolbar = app.querySelector('[data-testid="stHeader"] [data-testid="stToolbarActions"]');
    if (toolbar && chrome.parentElement !== toolbar) toolbar.prepend(chrome);

    const text = app.querySelector('.soc-demo-procedencia')?.textContent.trim();
    if (!text) provenance.remove();
    else {
      if (provenance.textContent !== text) provenance.textContent = text;
      if (provenance.parentElement !== chrome) control.before(provenance);
    }
  }

  const sync = () => {
    const mode = getComputedStyle(app).colorScheme === 'light' ? 'light' : 'dark';
    control.querySelectorAll('[data-soc-theme-option]').forEach(button => {
      button.setAttribute('aria-pressed', String(button.dataset.socThemeOption === mode));
    });
  };
  const save = mode => {
    try { window.localStorage.setItem(storageKey, mode); } catch { /* almacenamiento bloqueado */ }
  };
  const load = () => {
    try { return window.localStorage.getItem(storageKey); } catch { return null; }
  };
  const schemeObserver = new MutationObserver(sync);
  schemeObserver.observe(app, { attributes: true, attributeFilter: ['class', 'style'] });
  // Un cambio de página puede sustituir el toolbar o el texto de procedencia.
  const mountObserver = new MutationObserver(mount);
  mountObserver.observe(app, { childList: true, subtree: true });

  let switching = false;
  function apply(mode, button) {
    const menu = document.querySelector(menuSelector);
    if (switching || !menu) return;
    switching = true;
    app.classList.add('soc-theme-bridging');
    const observer = new MutationObserver(select);
    const timeout = window.setTimeout(() => finish(false), 1200);

    function finish(applied) {
      observer.disconnect();
      window.clearTimeout(timeout);
      if (menu.getAttribute('aria-expanded') === 'true' && (applied || !button)) menu.click();
      app.classList.remove('soc-theme-bridging');
      switching = false;
      status.textContent = !applied && button ? 'Usa las opciones de tema del menú de Streamlit.' : '';
      requestAnimationFrame(() => {
        sync();
        if (applied) button?.focus({ preventScroll: true });
      });
    }

    function select() {
      if (!document.querySelector(groupSelector)) return;
      // Conserva una elección explícita previa del menú. Para el primer uso
      // desde la opción «System», inicializa la demostración en oscuro.
      const previo = ['light', 'dark'].find(key => option(key)?.getAttribute('aria-checked') === 'true');
      const elegido = mode || previo || 'dark';
      const target = option(elegido);
      if (!target) return;
      if (target.getAttribute('aria-checked') !== 'true') target.click();
      save(elegido);
      finish(true);
    }

    observer.observe(document.body, { childList: true, subtree: true });
    if (menu.getAttribute('aria-expanded') !== 'true') menu.click();
    select();
  }

  document.addEventListener('click', event => {
    const button = event.target.closest('[data-soc-theme-option]');
    if (button && control.contains(button)) {
      // Espera a que termine la propagación para que el clic original no cierre
      // el menú que acaba de abrir su opción delegada.
      queueMicrotask(() => apply(button.dataset.socThemeOption, button));
      return;
    }
    if (event.isTrusted) {
      const native = Object.keys(modes).find(mode => option(mode)?.contains(event.target));
      if (native) save(native);
    }
  });

  // Plotly fija las dimensiones de cada capa SVG en pantalla. La vista de
  // impresión necesita escalarlas juntas al ancho del papel.
  const printLayers = [];
  window.addEventListener('beforeprint', () => {
    for (const svg of app.querySelectorAll('.svg-container > svg.main-svg[width][height]:not([viewBox])')) {
      svg.setAttribute('viewBox', `0 0 ${svg.getAttribute('width')} ${svg.getAttribute('height')}`);
      printLayers.push(svg);
    }
  });
  window.addEventListener('afterprint', () => {
    for (const svg of printLayers.splice(0)) svg.removeAttribute('viewBox');
  });

  requestAnimationFrame(() => {
    mount();
    sync();
    const saved = load();
    apply(Object.hasOwn(modes, saved) ? saved : null);
  });
})();
