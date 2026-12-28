import { useEffect, useLayoutEffect, useState, useSyncExternalStore, type RefObject } from 'react';

export interface Size {
  width: number;
  height: number;
}

/** Tamaño de un elemento, actualizado cuando cambia. */
export function useSize(ref: RefObject<HTMLElement | null>): Size {
  const [size, setSize] = useState<Size>({ width: 0, height: 0 });
  useLayoutEffect(() => {
    const element = ref.current;
    if (!element) return;
    const read = () => {
      const { offsetWidth: width, offsetHeight: height } = element;
      setSize((old) => (old.width === width && old.height === height ? old : { width, height }));
    };
    read();
    const observer = new ResizeObserver(read);
    observer.observe(element);
    return () => observer.disconnect();
  }, [ref]);
  return size;
}

export function useMedia(query: string): boolean {
  return useSyncExternalStore(
    (listener) => {
      const media = matchMedia(query);
      media.addEventListener('change', listener);
      return () => media.removeEventListener('change', listener);
    },
    () => matchMedia(query).matches,
  );
}

/** Ancho o alto de la ventana. Cambia, por ejemplo, al girar el teléfono. */
export function useWindowSide(side: 'innerWidth' | 'innerHeight'): number {
  return useSyncExternalStore(
    (listener) => {
      addEventListener('resize', listener);
      return () => removeEventListener('resize', listener);
    },
    () => window[side],
  );
}

/** Verdadero cuando las letras del sitio ya cargaron y se puede medir el texto. */
export function useFontsReady(): boolean {
  const [ready, setReady] = useState(false);
  useEffect(() => {
    let alive = true;
    void document.fonts.ready.then(() => alive && setReady(true));
    return () => {
      alive = false;
    };
  }, []);
  return ready;
}

export const COMPACT = '(max-width: 68.6875em)';
export const PHONE = '(max-width: 47.4375em)';
/** Un teléfono acostado, o una ventana baja: la ficha va a la derecha y el globo, al lado de la fecha. */
export const LOW = '(max-height: 33.75em) and (min-aspect-ratio: 4/3)';

/** Lo que tapa la muesca de la cámara a ese lado, con el teléfono acostado. */
export const notch = (side: 'left' | 'right') => parseFloat(getComputedStyle(document.documentElement).getPropertyValue(`--safe-${side}`)) || 0;
