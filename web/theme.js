// Vor dem Stylesheet ausführen, damit die richtige Farbpalette sofort erscheint.
(() => {
  const key = 'besuchsbericht.design';
  const system = matchMedia('(prefers-color-scheme: dark)');
  let mode = 'system';
  try {
    const saved = localStorage.getItem(key);
    if (['light', 'dark'].includes(saved)) mode = saved;
  } catch { /* Auch ohne freigegebenen Speicher bedienbar. */ }
  function apply() {
    document.documentElement.dataset.theme = mode === 'system' ?
      (system.matches ? 'dark' : 'light') : mode;
    document.documentElement.dataset.mode = mode;
  }
  apply();
  system.addEventListener('change', apply);
  document.addEventListener('DOMContentLoaded', () => {
    const select = document.getElementById('theme');
    select.value = mode;
    select.addEventListener('change', () => {
      mode = select.value;
      apply();
      try {
        if (mode === 'system') localStorage.removeItem(key);
        else localStorage.setItem(key, mode);
      } catch { /* Für diesen Tab bleibt die Wahl aktiv. */ }
    });
  });
})();
