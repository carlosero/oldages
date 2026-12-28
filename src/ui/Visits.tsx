import { siteUrl, t } from '../i18n';
import { insideHref } from '../lib/app';
import { canVisit, worlds, type Version, type World } from '../lib/content';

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

/** Las versiones de un mundo que tienen maqueta. */
export const visitable = (world: World): Version[] => world.versions.filter((version) => version.maquette);

export function Cover({ world }: { world: World }) {
  return <span className="visit-photo">{world.cover ? <img src={siteUrl(world.cover)} width="640" height="400" alt="" loading="lazy" /> : <Cube size={30} />}</span>;
}

/** Al final de la ficha de una maqueta, las demás. */
export function OtherVisits({ world }: { world: World }) {
  const others = worlds.filter((other) => other !== world && canVisit(other));
  if (!others.length) return null;
  return (
    <section className="other-visits">
      <h2>{t.visits.others}</h2>
      <ul>
        {others.map((other) => (
          <li key={other.id}>
            <a href={insideHref(other, visitable(other)[0])}>
              <Cover world={other} />
              <span>
                <span className="visit-name">{other.name}</span>
                <span className="visit-when">{other.when}</span>
              </span>
            </a>
          </li>
        ))}
      </ul>
    </section>
  );
}
