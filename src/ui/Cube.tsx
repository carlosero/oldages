import { t } from '../i18n';

/** El cubo señala, en todo el sitio, lo que se puede visitar en 3D. */
export function Cube({ size = 14 }: { size?: number }) {
  return (
    <svg className="cube" viewBox="0 0 24 24" width={size} height={size} aria-hidden="true">
      <path d="M12 2.500 21 7v10l-9 4.500L3 17V7zM3 7l9 4.500L21 7M12 11.500v10" />
    </svg>
  );
}

/** El cubo que va detrás de un nombre. Quien usa lector de pantalla oye qué significa. */
export function VisitMark({ size }: { size?: number }) {
  return (
    <>
      <Cube size={size} />
      <span className="unseen">, {t.visits.mark}</span>
    </>
  );
}
