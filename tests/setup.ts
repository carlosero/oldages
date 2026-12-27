import { loadScenes, speak } from '../src/i18n';

// En la página esto lo hace src/main.tsx. Las pruebas del inglés lo repiten con «en».
await speak('es');
await loadScenes();
