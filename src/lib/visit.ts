const SEEN = 'oldages:bienvenida';

/** La bienvenida sale solo la primera vez. Si el navegador no deja guardar nada, sale siempre. */
export function isNew(): boolean {
  try {
    return localStorage.getItem(SEEN) === null;
  } catch {
    return true;
  }
}

export function rememberVisit() {
  try {
    localStorage.setItem(SEEN, 'vista');
  } catch {
    // La página funciona igual: solo no se acuerda la próxima vez.
  }
}
