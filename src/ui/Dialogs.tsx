import { useEffect, useRef, type ReactNode } from 'react';
import { t } from '../i18n';
import { hrefTo, insideHref } from '../lib/app';
import { canVisit, eras, levelMeaning, LEVELS, myths, worlds, type World } from '../lib/content';
import { LevelIcon, LevelName } from './LevelIcon';
import { Cover, Cube, visitable, VisitMark } from './Visits';

const REPOSITORY = 'https://github.com/carlosero/oldages';

const SOURCES = [
  { ...t.about.sources.paleodem, url: 'https://zenodo.org/records/5460860' },
  { ...t.about.sources.paleomist, url: 'https://doi.pangaea.de/10.1594/PANGAEA.905800' },
  { ...t.about.sources.etopo, url: 'https://www.ncei.noaa.gov/products/etopo-global-relief-model' },
];

function Dialog({ title, wide, onClose, children }: { title: string; wide?: boolean; onClose: () => void; children: ReactNode }) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const element = dialog.current!;
    element.showModal();
    return () => element.close();
  }, []);
  return (
    <dialog
      ref={dialog}
      className={wide ? 'is-wide' : undefined}
      aria-labelledby="dialog-title"
      onClose={onClose}
      onClick={(event) => event.target === event.currentTarget && onClose()}
    >
      <div className="dialog-inside">
        <header className="dialog-head">
          <h1 id="dialog-title">{title}</h1>
          <button type="button" className="close" onClick={onClose} aria-label={t.menu.close}>
            <svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true">
              <path d="M3 3l10 10M13 3L3 13" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" />
            </svg>
          </button>
        </header>
        <div className="dialog-body">{children}</div>
      </div>
    </dialog>
  );
}

/** Las maquetas, con su foto. Se entra directo, sin pasar por la ficha. */
export function Visits({ onClose }: { onClose: () => void }) {
  return (
    <Dialog title={t.visits.title} onClose={onClose} wide>
      <p className="visits-intro">{t.visits.intro}</p>
      <ul className="visits">
        {worlds.filter(canVisit).map((world) => {
          const versions = visitable(world);
          return (
            <li key={world.id}>
              <a href={insideHref(world, versions[0])} onClick={onClose}>
                <Cover world={world} />
                <span className="visit-name">{world.name}</span>
                <span className="visit-when">{world.when}</span>
                <span className="visit-versions">
                  {versions.map((version) => (
                    <span key={version.id} className={`is-${version.level}`}>
                      <LevelIcon level={version.level} size={10} />
                      {version.name}
                    </span>
                  ))}
                </span>
              </a>
            </li>
          );
        })}
      </ul>
    </Dialog>
  );
}

export function WorldList({ onClose }: { onClose: () => void }) {
  const group = (title: string, worlds: World[]) => (
    <section>
      <h2>{title}</h2>
      <ul className="world-list">
        {worlds.map((world) => (
          <li key={world.id}>
            <a href={hrefTo(world)} onClick={onClose} className={`is-${world.level}`}>
              <LevelIcon level={world.level} size={13} />
              <span className="world-name">
                {world.name} {canVisit(world) && <VisitMark />}
              </span>
              {world.dated && <span className="world-when">{world.when}</span>}
              <span className="world-glimpse">{world.glimpse}</span>
            </a>
          </li>
        ))}
      </ul>
    </section>
  );
  return (
    <Dialog title={t.list.title} onClose={onClose}>
      <ul className="legend">
        {LEVELS.map((level) => (
          <li key={level}>
            <LevelName level={level} />
          </li>
        ))}
        <li className="visit-key">
          <Cube />
          {t.visits.mark.charAt(0).toUpperCase() + t.visits.mark.slice(1)}
        </li>
      </ul>
      {group(t.list.eras, eras)}
      {group(t.list.myths, myths)}
    </Dialog>
  );
}

export function About({ onClose }: { onClose: () => void }) {
  return (
    <Dialog title={t.about.title} onClose={onClose}>
      <h2>{t.about.levels}</h2>
      <p>{t.about.levelsIntro}</p>
      <dl className="levels">
        {LEVELS.map((level) => (
          <div key={level}>
            <dt>
              <LevelName level={level} />
            </dt>
            <dd>{levelMeaning[level].charAt(0).toUpperCase() + levelMeaning[level].slice(1)}</dd>
          </div>
        ))}
      </dl>

      <h2>{t.about.map}</h2>
      <ul className="sources">
        {SOURCES.map((source) => (
          <li key={source.url}>
            <a href={source.url} target="_blank" rel="noopener noreferrer">
              {source.name}
            </a>
            <span>
              {source.use} {source.licence}.
            </span>
          </li>
        ))}
      </ul>
      <p>{t.about.gapText}</p>

      <h2>{t.about.colours}</h2>
      <p>{t.about.coloursText}</p>

      <h2>{t.about.models}</h2>
      <p>
        {t.about.modelsText}{' '}
        <a href={`${REPOSITORY}/blob/main/CREDITS.md`} hrefLang="es" target="_blank" rel="noopener noreferrer">
          {t.about.credits}
        </a>
      </p>

      <h2>{t.about.text}</h2>
      <p>
        {t.about.textBody}{' '}
        <a href={`${REPOSITORY}/blob/main/content/compendio.md`} hrefLang="es" target="_blank" rel="noopener noreferrer">
          {t.about.compendium}
        </a>
      </p>

      <h2>{t.about.code}</h2>
      <p>
        {t.about.codeText}{' '}
        <a href={REPOSITORY} target="_blank" rel="noopener noreferrer">
          {t.about.repository}
        </a>
      </p>
    </Dialog>
  );
}
