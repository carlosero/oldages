import { useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import type { Insets } from '../engine/labels';
import { Stage, type Shot, type StageMarker, type Touch } from '../engine/stage';
import { siteUrl, t } from '../i18n';
import { hrefTo, insideHref, swap } from '../lib/app';
import { levelMeaning, LEVELS, type Level, type Version, type World } from '../lib/content';
import { findScene, groundOf, toStage, type ScenePiece, type SceneVersion, type SeaStop, type Source } from '../lib/scenes';
import { Arrow } from './Arrow';
import { LOW, PHONE, useFontsReady, useMedia, useSize } from './hooks';
import { LanguageLinks } from './LanguageLinks';
import { LevelIcon, LevelName } from './LevelIcon';
import { SeaControl } from './SeaControl';
import { OtherVisits } from './Visits';

interface Props {
  world: World;
  version: Version;
  /** Pieza elegida, si la dirección la nombra. */
  piece: string | null;
  insets: Insets;
  /** La maqueta ya se ve: el globo puede soltar la memoria. */
  onArrive: () => void;
}

type Status = 'loading' | 'ready' | 'failed' | 'offline' | 'stopped';

const COLORS: Record<Level, string> = { comprobado: '#8fd0b5', posible: '#e3b45c', especulativo: '#b7c0cc', relato: '#ee7d62' };
/** Lo que solo está para comparar no lleva ninguno de los cuatro. */
const NEUTRAL = '#ece7db';

/** Clase con el color de su nivel. Lo que solo está para comparar lleva uno neutro. */
const lookOf = ({ level }: ScenePiece) => `is-${level ?? 'compare'}`;

const shotOf = (act: SceneVersion): Shot => ({ at: toStage(act, act.view.at), from: act.view.from });
const shotOfPiece = (act: SceneVersion, { pins, from }: ScenePiece): Shot => ({ at: toStage(act, pins[0]), from });

/** La maqueta de un mundo: el dibujo, sus marcas, el botón que separa lo supuesto y la ficha. */
export default function SceneView({ world, version, piece, insets: panels, onArrive }: Props) {
  const scene = findScene(world.id)!;
  const act = scene.versions[version.id];
  const holder = useRef<HTMLDivElement>(null);
  const pinBox = useRef<HTMLDivElement>(null);
  const controls = useRef<HTMLDivElement>(null);
  const tools = useRef<HTMLDivElement>(null);
  const stage = useRef<Stage>(null);
  const [status, setStatus] = useState<Status>('loading');
  const [split, setSplit] = useState(false);
  const start = act.sea?.start ?? 0;
  const [tide, setTide] = useState(start);
  const [shownAct, setShownAct] = useState(act);
  if (shownAct !== act) {
    setShownAct(act);
    setTide(start);
  }
  const ruler = useRef<HTMLParagraphElement>(null);
  const fontsReady = useFontsReady();
  // En un teléfono los mandos cruzan todo lo que deja la ficha: lo que se mira va por encima.
  const [phone, low] = [useMedia(PHONE), useMedia(LOW)];
  const { height: toolsHeight } = useSize(tools);
  const insets = useMemo(() => (phone || low ? { ...panels, bottom: panels.bottom + toolsHeight } : panels), [panels, phone, low, toolsHeight]);
  const chosen = act.pieces.find(({ id }) => id === piece) ?? null;

  const select = (id: string | null) => swap(insideHref(world, version, id));
  const touched = useRef<string | null>(null);
  const touch = (at: Touch | null) => {
    const item = act.pieces.find(({ id }) => id === at?.piece);
    touched.current = item?.id ?? null;
    if (at && item) stage.current?.approach(at.point, shotOfPiece(act, item));
    select(item?.id ?? null);
  };
  const latest = useRef({ insets, onArrive, select, touch });
  latest.current = { insets, onArrive, select, touch };

  useEffect(() => {
    const canvas = document.createElement('canvas');
    canvas.setAttribute('role', 'application');
    canvas.setAttribute('aria-label', t.maquette.label);
    canvas.tabIndex = 0;
    holder.current!.prepend(canvas);
    let engine: Stage;
    try {
      engine = new Stage(canvas, {
        onReady: () => {
          setStatus('ready');
          latest.current.onArrive();
        },
        onError: (error) => {
          console.error(error);
          setStatus('offline');
          // El globo de detrás no dejaría leer el aviso.
          latest.current.onArrive();
        },
        onStop: () => setStatus('stopped'),
        onTouch: (at) => latest.current.touch(at),
      });
    } catch (error) {
      console.error(error);
      canvas.remove();
      setStatus('failed');
      latest.current.onArrive();
      return;
    }
    stage.current = engine;
    if (import.meta.env.DEV) Object.assign(window, { stage: engine });
    engine.setInsets(latest.current.insets, true);
    engine.setRuler(ruler.current);
    return () => {
      engine.dispose();
      canvas.remove();
      stage.current = null;
    };
  }, []);

  useEffect(() => {
    if (!stage.current) return;
    setStatus('loading');
    void stage.current.show({
      base: siteUrl(`scenes/${scene.folder}/`),
      file: act.file,
      version: scene.version,
      images: act.images,
      looks: act.pieces.map(({ id, level, backdrop, span, buoy }) => ({
        id,
        supposed: level !== undefined && level !== 'comprobado',
        color: level ? COLORS[level] : NEUTRAL,
        backdrop,
        span,
        buoy,
      })),
      sea: act.sea?.stops.map(({ level }) => level),
      tide: act.sea?.start ?? 0,
      view: shotOf(act),
      ground: groundOf(scene, version.id, act),
      nearest: Math.min(...act.pieces.map(({ from }) => from[2])),
    });
  }, [scene, act, version]);

  useLayoutEffect(() => stage.current?.setInsets(insets), [insets]);
  useEffect(() => stage.current?.setSplit(split), [split]);
  useEffect(() => stage.current?.setTide(tide), [tide]);

  const ready = status === 'ready';
  useEffect(() => {
    stage.current?.select(chosen?.id ?? null);
    // La que se tocó en el dibujo ya está a la vista. A la elegida en la lista hay que ir, y si el mar la tapa, apartarlo.
    if (chosen && ready && chosen.id !== touched.current) {
      stage.current?.flyTo(shotOfPiece(act, chosen));
      setTide((now) => stage.current?.stopFor(chosen.id, chosen.pins[0][2], now) ?? now);
    }
    touched.current = null;
  }, [act, chosen, ready]);

  const pins = useMemo(() => act.pieces.flatMap((item) => item.pins.map((at, index) => ({ item, at, index }))), [act]);
  useLayoutEffect(() => {
    const elements = [...(pinBox.current?.children ?? [])] as HTMLElement[];
    const markers: StageMarker[] = pins.map(({ item, at }, index) => ({
      piece: item.id,
      at: toStage(act, at),
      near: item.from[2],
      element: elements[index],
      label: elements[index].querySelector<HTMLElement>('.pin-label'),
      main: item.main ?? false,
    }));
    stage.current?.setMarkers(markers, [...controls.current!.querySelectorAll('.way-back, .languages, .split button, .scale, .split-key, .sea')]);
  }, [act, pins, ready, fontsReady, split]);

  useEffect(() => {
    const close = (event: KeyboardEvent) => {
      if (event.key !== 'Escape' || document.querySelector('dialog[open]')) return;
      if (chosen) latest.current.select(null);
      else location.hash = hrefTo(world, version);
    };
    addEventListener('keydown', close);
    return () => removeEventListener('keydown', close);
  }, [world, version, chosen]);

  return (
    <>
      <div className={`maquette is-${status}`} ref={holder}>
        <div className="pins" ref={pinBox}>
          {pins.map(({ item, index }) => (
            <div key={`${item.id}-${index}`} className={`pin ${lookOf(item)}${item.main ? ' is-main' : ''}${item === chosen ? ' is-chosen' : ''}`}>
              <PieceLink world={world} version={version} piece={item}>
                <PieceIcon piece={item} size={item.main ? 13 : 10} />
                <span className="pin-label">{item.name}</span>
              </PieceLink>
            </div>
          ))}
        </div>
      </div>
      {status !== 'ready' && (
        <p className={`globe-status maquette-status is-${status}`} role="status">
          {t.maquette[status]}
        </p>
      )}

      <div ref={controls}>
        <a className="way-back" href={hrefTo(world, version)}>
          <Arrow />
          {t.maquette.back}
        </a>
        <LanguageLinks />
        <div className="tools" ref={tools} hidden={status === 'failed' || status === 'offline'}>
          {act.sea && <SeaControl stops={act.sea.stops} at={tide} onChange={setTide} />}
          <SplitSwitch levels={act.pieces} on={split} onChange={setSplit}>
            {/* La escala solo vale para quien ve el dibujo. */}
            <p className="scale" ref={ruler} aria-hidden="true" />
          </SplitSwitch>
        </div>
      </div>

      <article className={`card maquette-card is-${version.level}`} aria-labelledby="scene-title">
        <header className="card-head">
          <p className="card-when">{act.when}</p>
          <h1 id="scene-title">{scene.title}</h1>
          <a className="close" href={hrefTo(world, version)} aria-label={t.maquette.back}>
            <svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true">
              <path d="M3 3l10 10M13 3L3 13" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" />
            </svg>
          </a>
          <nav className="versions" aria-label={t.card.versions}>
            {world.versions
              .filter((option) => option.maquette)
              .map((option) => (
                <a
                  key={option.id}
                  href={insideHref(world, option)}
                  className={`version is-${option.level}`}
                  aria-current={option === version ? 'true' : undefined}
                >
                  <LevelIcon level={option.level} size={11} />
                  {option.name}
                </a>
              ))}
          </nav>
        </header>
        {chosen ? (
          <PieceText key={chosen.id} piece={chosen} back={() => latest.current.select(null)} />
        ) : (
          <Overview key={`${world.id}/${version.id}`} world={world} version={version} act={act} stop={act.sea?.stops[Math.round(tide)]} onWhole={() => stage.current?.flyTo(shotOf(act))} />
        )}
      </article>
    </>
  );
}

function PieceLink({ world, version, piece, children }: { world: World; version: Version; piece: ScenePiece; children: React.ReactNode }) {
  const href = insideHref(world, version, piece.id);
  return (
    <a
      href={href}
      onClick={(event) => {
        event.preventDefault();
        swap(href);
      }}
    >
      {children}
    </a>
  );
}

/** El icono del nivel de una pieza. Lo que solo está para comparar lleva una medida acotada, sin ningún nivel. */
function PieceIcon({ piece: { level }, size }: { piece: ScenePiece; size: number }) {
  if (level) return <LevelIcon level={level} size={size} />;
  return (
    <svg className="level-icon" viewBox="0 0 12 12" width={size} height={size} aria-hidden="true">
      <path d="M6 1.25v9.5M2.75 1.25h6.5M2.75 10.75h6.5" fill="none" stroke="currentColor" strokeWidth="1.8" />
    </svg>
  );
}

function SplitSwitch({ levels, on, onChange, children }: { levels: ScenePiece[]; on: boolean; onChange: (on: boolean) => void; children: React.ReactNode }) {
  const present = LEVELS.filter((level) => levels.some((piece) => piece.level === level));
  return (
    <div className="split">
      <button type="button" role="switch" aria-checked={on} onClick={() => onChange(!on)}>
        <span className="split-track" aria-hidden="true" />
        {t.maquette.split}
      </button>
      {children}
      <p className="split-key">
        {present.map((level) => (
          <span key={level}>
            <LevelName level={level} />
            {on && <span className="split-look">, {level === 'comprobado' ? t.maquette.solid : t.maquette.glass}</span>}
          </span>
        ))}
      </p>
    </div>
  );
}

function Overview({ world, version, act, stop, onWhole }: { world: World; version: Version; act: SceneVersion; stop?: SeaStop; onWhole: () => void }) {
  const tale = version.level === 'relato';
  return (
    <div className="card-body" tabIndex={-1}>
      {tale && (
        <p className="level-line">
          <LevelName level={version.level} />
          <span>: {levelMeaning[version.level]}</span>
        </p>
      )}
      {act.against && (
        <section className="against">
          <h2>{t.card.against}</h2>
          <p>
            {act.against.text} <Sources sources={act.against.sources} />
          </p>
        </section>
      )}
      {stop && (
        <section className="sea-note" aria-live="polite">
          <h2>{stop.label}</h2>
          <p>{stop.note}</p>
        </section>
      )}
      <p className={`scene${tale ? ' is-tale' : ''}`}>{act.intro}</p>
      {act.missing && <p className="caveat">{act.missing}</p>}
      <section className="pieces">
        <h2>{t.maquette.pieces}</h2>
        <ul>
          {act.pieces.map((piece) => (
            <li key={piece.id}>
              <PieceLink world={world} version={version} piece={piece}>
                <PieceIcon piece={piece} size={11} />
                <span>{piece.name}</span>
              </PieceLink>
            </li>
          ))}
        </ul>
      </section>
      <button type="button" className="place" onClick={onWhole}>
        <LevelIcon level={version.level} size={12} />
        <span>{t.maquette.whole}</span>
      </button>
      <OtherVisits world={world} />
    </div>
  );
}

function PieceText({ piece, back }: { piece: ScenePiece; back: () => void }) {
  const title = useRef<HTMLHeadingElement>(null);
  useEffect(() => title.current?.focus({ preventScroll: true }), []);
  return (
    <div className={`card-body piece ${lookOf(piece)}`} tabIndex={-1}>
      <button type="button" className="piece-back" onClick={back}>
        <Arrow />
        {t.maquette.all}
      </button>
      <div>
        <h2 ref={title} tabIndex={-1}>
          {piece.name}
        </h2>
        <p className="level-line">
          {piece.level ? (
            <>
              <LevelName level={piece.level} />
              <span>: {levelMeaning[piece.level]}</span>
            </>
          ) : (
            <>
              <span className="level-name">
                <PieceIcon piece={piece} size={12} />
                {t.maquette.compare}
              </span>
              <span>: {t.maquette.notHere}</span>
            </>
          )}
        </p>
      </div>
      <p className={`scene${piece.level === 'relato' ? ' is-tale' : ''}`}>{piece.text}</p>
      {piece.against && (
        <section className="against">
          <h2>{t.card.against}</h2>
          <p>
            {piece.against} <Sources sources={piece.againstSources ?? []} />
          </p>
        </section>
      )}
      <p className="piece-source">
        {piece.sources.length === 0 ? (
          t.maquette.noSource
        ) : (
          <>
            {piece.sources.length > 1 ? t.maquette.sources : t.maquette.source}: <Sources sources={piece.sources} />
          </>
        )}
      </p>
    </div>
  );
}

function Sources({ sources }: { sources: Source[] }) {
  return sources.map(({ name, url }, at) => (
    <span key={url}>
      {at > 0 && '; '}
      <a href={url} target="_blank" rel="noopener noreferrer">
        {name}
      </a>
    </span>
  ));
}
