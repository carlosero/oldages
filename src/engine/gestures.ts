/** Cuánto puede moverse el dedo, en píxeles, para que siga siendo un toque. */
export const SLACK = 7;

/**
 * Los nombres flotan sobre el dibujo y se quedarían con los gestos que empiezan encima de ellos.
 * Aquí se los pasan al lienzo: la rueda, al momento; el dedo, en cuanto arrastra o llega otro dedo.
 * Un toque sin arrastrar sigue abriendo el enlace.
 */
export function passGestures(holder: HTMLElement, canvas: HTMLCanvasElement, signal: AbortSignal) {
  const waiting = new Map<number, PointerEvent>();
  let passed = false;
  const pass = (start: PointerEvent) => {
    waiting.delete(start.pointerId);
    passed = true;
    canvas.dispatchEvent(new PointerEvent('pointerdown', start));
  };
  holder.addEventListener(
    'wheel',
    (event) => {
      if (event.target === canvas) return;
      event.preventDefault();
      canvas.dispatchEvent(new WheelEvent('wheel', event));
    },
    { signal, passive: false },
  );
  holder.addEventListener('dragstart', (event) => event.preventDefault(), { signal });
  holder.addEventListener(
    'pointerdown',
    (event) => {
      if (!event.isTrusted) return; // Es uno de los que se pasan aquí.
      if (event.isPrimary) passed = false;
      if (event.target !== canvas) waiting.set(event.pointerId, event);
      // Dos dedos son un pellizco, aunque el que está sobre el nombre no se mueva.
      if (!event.isPrimary) [...waiting.values()].forEach(pass);
    },
    { signal, capture: true },
  );
  document.addEventListener(
    'pointermove',
    ({ pointerId, clientX, clientY }) => {
      const start = waiting.get(pointerId);
      if (start && Math.hypot(clientX - start.clientX, clientY - start.clientY) >= SLACK) pass(start);
    },
    { signal },
  );
  for (const end of ['pointerup', 'pointercancel'] as const) {
    document.addEventListener(end, ({ pointerId }) => waiting.delete(pointerId), { signal });
  }
  // Safari da por pulsado el botón desde el que se arrastró: ese clic sobra. Los del teclado, no.
  holder.addEventListener('keydown', () => (passed = false), { signal, capture: true });
  holder.addEventListener(
    'click',
    (event) => {
      if (!passed || event.detail === 0) return;
      event.preventDefault();
      event.stopPropagation();
    },
    { signal, capture: true },
  );
}
