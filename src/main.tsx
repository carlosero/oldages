import '@fontsource-variable/alegreya/wght.css';
import '@fontsource-variable/alegreya/wght-italic.css';
import '@fontsource/alegreya-sans/400.css';
import '@fontsource/alegreya-sans/400-italic.css';
import '@fontsource/alegreya-sans/500.css';
import '@fontsource/alegreya-sans/700.css';
import './styles.css';
import { createRoot } from 'react-dom/client';
import { speak } from './i18n';

// La aplicación lee sus textos al cargarse: primero llegan los del idioma de la página.
void speak(document.documentElement.lang)
  .then(() => import('./App'))
  .then(({ App }) => createRoot(document.getElementById('root')!).render(<App />));
