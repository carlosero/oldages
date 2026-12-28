import { useEffect, useRef, type KeyboardEvent } from 'react';
import { seaText } from '../engine/water';
import { t } from '../i18n';
import type { SeaStop } from '../lib/scenes';

interface Props {
  stops: SeaStop[];
  /** Entre dos paradas el agua queda a media altura. */
  at: number;
  onChange: (at: number) => void;
}

/** Recorre las paradas del mar. Al soltar, el agua sigue hasta la parada más cercana. */
export function SeaControl({ stops, at, onChange }: Props) {
  const last = stops.length - 1;
  const { label } = stops[Math.round(at)];
  const level = seaText(stops.map((stop) => stop.level), at, t.time.locale);
  const input = useRef<HTMLInputElement>(null);
  // El `onChange` de React avisa en cada movimiento. El `change` del navegador llega una vez, al soltar y después del
  // último movimiento: con `pointerup`, en Firefox el agua se quedaba entre dos paradas.
  useEffect(() => {
    const slider = input.current;
    const settle = () => onChange(Math.round(Number(slider!.value)));
    slider?.addEventListener('change', settle);
    return () => slider?.removeEventListener('change', settle);
  }, [onChange]);
  // Con las flechas se va de parada en parada: entre medias no hay nada que leer.
  const step = (event: KeyboardEvent) => {
    const goal: Record<string, number> = {
      ArrowRight: Math.floor(at) + 1,
      ArrowUp: Math.floor(at) + 1,
      PageUp: Math.floor(at) + 1,
      ArrowLeft: Math.ceil(at) - 1,
      ArrowDown: Math.ceil(at) - 1,
      PageDown: Math.ceil(at) - 1,
      Home: 0,
      End: last,
    };
    if (!(event.key in goal)) return;
    event.preventDefault();
    onChange(Math.min(last, Math.max(0, goal[event.key])));
  };
  return (
    <div className="sea">
      <p>
        <span>
          {t.maquette.sea} <span className="sea-level">{level}</span>
        </span>{' '}
        <strong>{label}</strong>
      </p>
      <input
        ref={input}
        type="range"
        min={0}
        max={last}
        step="any"
        value={at}
        aria-label={t.maquette.sea}
        aria-valuetext={`${label}, ${level}`}
        style={{ '--stops': last, '--at': at / last } as React.CSSProperties}
        onChange={(event) => onChange(Number(event.target.value))}
        onKeyDown={step}
        onBlur={() => onChange(Math.round(at))}
      />
    </div>
  );
}
