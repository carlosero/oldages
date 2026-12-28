import { memo, useMemo, useRef, useState, type CSSProperties, type KeyboardEvent, type PointerEvent } from 'react';
import type { Manifest } from '../engine/moment';
import { t } from '../i18n';
import { activeIds, clock, hrefTo, manifest as manifestStore, rememberDate, route, scrubTo, stops } from '../lib/app';
import { canVisit, eras, findWorld } from '../lib/content';
import { useDerived, useStore } from '../lib/store';
import { formatAgo, formatCalendar, NEWEST, OLDEST, PERIODS, TICKS, toPosition, toYears, usesCalendar } from '../lib/time';
import { useFontsReady, useSize } from './hooks';
import { layOut, textScale, type Bar } from './layout';
import { LevelIcon } from './LevelIcon';
import { VisitMark } from './Visits';

const Lanes = memo(function Lanes({ bars, active, named, current }: { bars: Bar[]; active: string; named: boolean; current: string }) {
  const lanes = Math.max(...bars.map((bar) => bar.lane)) + 1;
  const now = active.split(',');
  return (
    <div className="lanes" style={{ '--lanes': lanes } as CSSProperties}>
      {bars.map(({ world, start, end, left, right, lane }) => {
        const classes = ['bar', `is-${world.level}`];
        if (now.includes(world.id)) classes.push('is-active');
        if (world.id === current) classes.push('is-current');
        if (world.undated) classes.push('is-undated');
        if (world.openStart) classes.push('opens-left');
        if (world.openEnd) classes.push('opens-right');
        if (left < start) classes.push('is-mirrored');
        const style = { left, width: right - left, '--lane': lane } as CSSProperties;
        const span = <span className="bar-span" style={{ left: start - left, width: end - start }} />;
        if (!named) {
          return (
            <span key={world.id} className={classes.join(' ')} style={style}>
              {span}
            </span>
          );
        }
        return (
          <a key={world.id} className={classes.join(' ')} style={style} href={hrefTo(world)} title={world.when}>
            <LevelIcon level={world.level} size={10} />
            <span className="bar-name">{world.name}</span>
            {canVisit(world) && <VisitMark size={13} />}
            {span}
          </a>
        );
      })}
    </div>
  );
});

/** Curva del nivel del mar en los últimos 80.000 años, sobre el eje. */
const SeaCurve = memo(function SeaCurve({ manifest }: { manifest: Manifest | null }) {
  if (!manifest) return null;
  const oldest = manifest.ice[manifest.ice.length - 1].years;
  const left = toPosition(oldest);
  const points = manifest.ice.map(({ years, sea }) => [((toPosition(years) - left) / (1 - left)) * 1000, (-sea / 130) * 100]);
  const line = points.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(' L');
  return (
    <svg className="sea-curve" style={{ left: `${left * 100}%`, width: `${(1 - left) * 100}%` }} viewBox="0 0 1000 100" preserveAspectRatio="none" aria-hidden="true">
      <path d={`M${line} L0,100 L1000,100 Z`} />
    </svg>
  );
});

const Scale = memo(function Scale({ width }: { width: number }) {
  const ticks: { label: string; x: number }[] = [];
  const letter = 3.6 * textScale();
  for (const [years, label] of TICKS) {
    const x = toPosition(years) * width;
    const half = label.length * letter + 9;
    const previous = ticks[ticks.length - 1];
    if (x - half < 0 || x + half > width) continue;
    if (previous && x - half < previous.x + previous.label.length * letter + 9) continue;
    ticks.push({ label, x });
  }
  return (
    <>
      <div className="periods" aria-hidden="true">
        {PERIODS.slice(0, -1).map(([name, from, to]) => (
          <span key={name} title={name} style={{ left: `${toPosition(from) * 100}%`, right: `${(1 - toPosition(to)) * 100}%` }} />
        ))}
      </div>
      <div className="ticks" aria-hidden="true">
        {ticks.map(({ label, x }) => (
          <span key={label} style={{ left: x }}>
            {label}
          </span>
        ))}
      </div>
    </>
  );
});

function Handle({ hint }: { hint: boolean }) {
  const { years } = useStore(clock);
  const at = toPosition(years);
  // Cerca de hoy la pista no cabe a la derecha.
  return (
    <div className="handle" style={{ left: `${at * 100}%` }} data-late={at > 0.8 || undefined} aria-hidden="true">
      {hint && <span>{t.timeline.hint}</span>}
    </div>
  );
}

export function Timeline({ compact }: { compact: boolean }) {
  const track = useRef<HTMLDivElement>(null);
  const dragging = useRef(false);
  const [moved, setMoved] = useState(false);
  const { width } = useSize(track);
  const fontsReady = useFontsReady();
  const manifest = useStore(manifestStore);
  const active = useDerived(clock, ({ years }) => activeIds(years));
  const current = useStore(route).world?.id ?? '';
  const slot = useDerived(clock, ({ years }) => Math.round(toPosition(years) * 1000));
  // fontsReady está aquí para volver a medir los nombres cuando llega la letra del sitio.
  const bars = useMemo(() => (width ? layOut(eras, width, !compact) : []), [width, compact, fontsReady]);

  const follow = (x: number) => {
    const box = track.current!.getBoundingClientRect();
    scrubTo(toYears((x - box.left) / box.width));
  };
  const down = (event: PointerEvent<HTMLDivElement>) => {
    if (event.button !== 0 || (event.target as Element).closest('a')) return;
    dragging.current = true;
    setMoved(true);
    event.currentTarget.setPointerCapture(event.pointerId);
    follow(event.clientX);
  };
  const move = (event: PointerEvent) => dragging.current && follow(event.clientX);
  const up = () => {
    if (!dragging.current) return;
    dragging.current = false;
    rememberDate();
  };

  const keys = (event: KeyboardEvent) => {
    const { years } = clock.get();
    const at = toPosition(years);
    const nudge = event.shiftKey ? 0.02 : 0.004;
    const next = {
      ArrowLeft: () => toYears(at - nudge),
      ArrowDown: () => toYears(at - nudge),
      ArrowRight: () => toYears(at + nudge),
      ArrowUp: () => toYears(at + nudge),
      PageUp: () => stops.findLast((world) => world.moment! > years * 1.001)?.moment ?? OLDEST,
      PageDown: () => stops.find((world) => world.moment! < years * 0.999)?.moment ?? NEWEST,
      Home: () => OLDEST,
      End: () => NEWEST,
    }[event.key];
    if (!next) return;
    event.preventDefault();
    setMoved(true);
    scrubTo(next());
    rememberDate();
  };

  const years = toYears(slot / 1000);
  return (
    <div className="timeline" onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={up}>
      <div className="track" ref={track}>
        {bars.length > 0 && <Lanes bars={bars} active={active} named={!compact} current={current} />}
        <div
          className="axis"
          role="slider"
          tabIndex={0}
          aria-label={t.timeline.label}
          aria-valuemin={0}
          aria-valuemax={1000}
          aria-valuenow={slot}
          aria-valuetext={usesCalendar(years) ? `${formatCalendar(years)}, ${formatAgo(years)}` : formatAgo(years)}
          onKeyDown={keys}
        >
          <SeaCurve manifest={manifest} />
          <span className="sea-name">{t.timeline.seaCurve}</span>
          <Scale width={width} />
        </div>
        <Handle hint={!compact && !moved} />
      </div>
    </div>
  );
}

/** En pantallas pequeñas los nombres no caben en la línea: se muestran los de esta fecha. */
export function ActiveWorlds() {
  const active = useDerived(clock, ({ years }) => activeIds(years));
  const list = active.split(',').map(findWorld).filter((world) => world !== undefined);
  return (
    <ul className="chips" aria-label={t.timeline.now}>
      {list.map((world) => (
        <li key={world.id}>
          <a className={`chip is-${world.level}`} href={hrefTo(world)}>
            <LevelIcon level={world.level} size={11} />
            {world.name}
            {canVisit(world) && <VisitMark />}
          </a>
        </li>
      ))}
    </ul>
  );
}
