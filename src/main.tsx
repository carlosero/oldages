import '@fontsource-variable/alegreya/wght.css';
import '@fontsource-variable/alegreya/wght-italic.css';
import '@fontsource/alegreya-sans/400.css';
import '@fontsource/alegreya-sans/400-italic.css';
import '@fontsource/alegreya-sans/500.css';
import '@fontsource/alegreya-sans/700.css';
import './styles.css';
import { createRoot } from 'react-dom/client';
import { speak } from './i18n';

const root = document.getElementById('root')!;

/** Pase lo que pase, la página no se queda en negro. El aviso viene en el HTML porque los textos pueden no haber llegado. */
function lost(error: unknown) {
  console.error(error);
  // React vacía la página justo después de avisar.
  setTimeout(() => {
    const [note, button] = [document.createElement('p'), document.createElement('button')];
    note.textContent = root.dataset.lost!;
    button.textContent = root.dataset.reload!;
    button.onclick = () => location.reload();
    const box = document.createElement('div');
    box.className = 'globe-status lost';
    box.setAttribute('role', 'alert');
    box.append(note, button);
    root.replaceChildren(box);
  });
}

// La aplicación lee sus textos al cargarse: primero llegan los del idioma de la página.
speak(document.documentElement.lang)
  .then(() => import('./App'))
  .then(({ App }) => createRoot(root, { onUncaughtError: lost }).render(<App />))
  .catch(lost);
