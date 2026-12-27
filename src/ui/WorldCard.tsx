import { useEffect, useRef } from 'react';
import { t } from '../i18n';
import { go, HOME, hrefTo, insideHref, MYTHS, neighbours } from '../lib/app';
import { findNote, isActive, levelMeaning, momentOf, placeOf, type Spot, type Version, type World } from '../lib/content';
import { formatAgo, formatCalendar, usesCalendar } from '../lib/time';
import { LevelIcon, LevelName } from './LevelIcon';
import { BlockView, NoteView, RichText, TableView } from './RichText';

interface Props {
  world: World;
  version: Version;
  onPlace: (place: { lat: number; lon: number }, zoom: number) => void;
}

/** Una versión puede contar otra fecha que su mundo, como la Giza de Alterwelt: entonces se muestra la suya. */
function whenOf(world: World, { moment }: Version): string {
  if (moment === undefined || world.undated || isActive(world, moment)) return world.when;
  return t.reading.ago(formatAgo(moment));
}

export function WorldCard({ world, version, onPlace }: Props) {
  const title = useRef<HTMLHeadingElement>(null);
  const body = useRef<HTMLDivElement>(null);
  const home = world.dated ? HOME : MYTHS;

  useEffect(() => {
    title.current?.focus({ preventScroll: true });
    body.current?.scrollTo(0, 0);
  }, [world]);

  useEffect(() => {
    const close = (event: KeyboardEvent) => {
      if (event.key === 'Escape' && !document.querySelector('dialog[open]')) go(home);
    };
    addEventListener('keydown', close);
    return () => removeEventListener('keydown', close);
  }, [home]);

  const scene = findNote(world, version.scene)!;
  const against = (version.against ?? []).map((label) => findNote(world, label)!);
  // Las escenas de las otras versiones se leen en su pestaña; el resto acompaña siempre.
  const scenes = new Set(world.versions.map((option) => option.scene));
  const rest = world.notes.filter((note) => !(note.label && scenes.has(note.label)) && !against.includes(note));
  const spots = (world.spots ?? []).filter((spot) => !spot.version || spot.version === version.id);
  const place = placeOf(world, version);
  const moment = world.dated ? momentOf(world, version) : undefined;
  const { before, after } = neighbours(world);
  const tale = version.level === 'relato';

  return (
    <article className={`card is-${version.level}`} aria-labelledby="card-title">
      <header className="card-head">
        <p className="card-when">{whenOf(world, version)}</p>
        <h1 id="card-title" ref={title} tabIndex={-1}>
          {world.title}
        </h1>
        <a className="close" href={home} aria-label={t.menu.close}>
          <svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true">
            <path d="M3 3l10 10M13 3L3 13" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" />
          </svg>
        </a>
        {world.versions.length > 1 && (
          <nav className="versions" aria-label={t.card.versions}>
            {world.versions.map((option) => (
              <a
                key={option.id}
                href={hrefTo(world, option)}
                className={`version is-${option.level}`}
                aria-current={option === version ? 'true' : undefined}
              >
                <LevelIcon level={option.level} size={11} />
                {option.name}
              </a>
            ))}
          </nav>
        )}
      </header>

      <div className="card-body" ref={body} tabIndex={-1}>
        <p className="level-line">
          <LevelName level={version.level} />
          <span>: {levelMeaning[version.level]}</span>
        </p>

        <div className={`scene${tale ? ' is-tale' : ''}`}>
          <p>
            <RichText content={scene.text} sentence />
          </p>
          {scene.items && (
            <ul>
              {scene.items.map((item, at) => (
                <li key={at}>
                  <RichText content={item} />
                </li>
              ))}
            </ul>
          )}
          {scene.table && <TableView table={scene.table} />}
        </div>

        {version.maquette && (
          <a className="enter" href={insideHref(world, version)}>
            <svg viewBox="0 0 24 24" width="30" height="30" aria-hidden="true">
              <path d="M12 3.500 21 8v8l-9 4.500L3 16V8zM3 8l9 4.500L21 8M12 12.500v8" />
            </svg>
            <span>
              <strong>{t.maquette.enter}</strong>
              {t.maquette.enterNote}
            </span>
          </a>
        )}

        {against.length > 0 && (
          <section className="against">
            <h2>{t.card.against}</h2>
            {against.map((note) => (
              <p key={note.label}>
                <RichText content={note.text} sentence />
              </p>
            ))}
          </section>
        )}

        {world.caveat && <p className="caveat">{world.caveat}</p>}

        {place && (
          <button className="place" type="button" onClick={() => onPlace(place, world.zoom)} aria-label={t.card.go(place.name)}>
            <LevelIcon level={version.level} size={12} />
            <span>{place.name}</span>
            {moment && <span className="place-date">{usesCalendar(moment) ? formatCalendar(moment) : formatAgo(moment)}</span>}
          </button>
        )}

        {spots.length > 0 && <Spots spots={spots} onPlace={onPlace} />}

        {rest.map((note, at) => (
          <NoteView key={note.label ?? at} note={note} />
        ))}

        {world.extras.map((extra, at) =>
          extra.title ? (
            <details key={at} className="extra">
              <summary>{extra.title}</summary>
              {extra.blocks.map((block, index) => (
                <BlockView key={index} block={block} />
              ))}
            </details>
          ) : (
            <div key={at} className="extra">
              {extra.blocks.map((block, index) => (
                <BlockView key={index} block={block} />
              ))}
            </div>
          ),
        )}

        <nav className="neighbours">
          {before && (
            <a href={hrefTo(before)} className="before">
              <span>{world.dated ? t.card.before : t.card.previous}</span>
              {before.name}
            </a>
          )}
          {after && (
            <a href={hrefTo(after)} className="after">
              <span>{world.dated ? t.card.after : t.card.next}</span>
              {after.name}
            </a>
          )}
        </nav>
      </div>
    </article>
  );
}

function Spots({ spots, onPlace }: { spots: Spot[]; onPlace: Props['onPlace'] }) {
  return (
    <section className="spots">
      <h2>{t.card.places}</h2>
      <ul>
        {spots.map((spot) => (
          <li key={spot.name}>
            <button type="button" onClick={() => onPlace(spot, 3.2)}>
              <LevelIcon level={spot.level} size={10} />
              <span>
                <strong>{spot.name}:</strong> <span className="spot-note">{spot.note.charAt(0).toLowerCase() + spot.note.slice(1)}</span>
              </span>
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
