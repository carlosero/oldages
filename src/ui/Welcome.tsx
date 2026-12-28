import { useEffect } from 'react';
import { t } from '../i18n';
import { LEVELS } from '../lib/content';
import { Cross } from './Cross';
import { useMedia } from './hooks';
import { LevelName } from './LevelIcon';
import { Cube } from './Visits';

const Turn = () => (
  <svg viewBox="0 0 40 40" width="40" height="40" aria-hidden="true">
    <circle cx="20" cy="16" r="12.5" />
    <ellipse cx="20" cy="16" rx="5.5" ry="12.5" />
    <path d="M7.5 16h25M7 31.5c3.5 3 8 4.5 13 4.5s9.5-1.5 13-4.5M11.5 30.5 7 31.5l.5 4.5M28.5 30.5l4.5 1-.5 4.5" />
  </svg>
);

const Travel = () => (
  <svg viewBox="0 0 40 40" width="40" height="40" aria-hidden="true">
    <path d="M3 18h34M7.5 13.5 3 18l4.5 4.5M32.5 13.5 37 18l-4.5 4.5M8 30v3M14 30v3M20 30v3M26 30v3M32 30v3" />
    <circle cx="20" cy="18" r="5" fill="currentColor" />
  </svg>
);

/** Lo que se puede hacer en el sitio. Sale en la bienvenida y al principio de «Cómo funciona». */
export function HowTo() {
  const touch = useMedia('(pointer: coarse)');
  const steps = [
    { name: t.how.turn, note: touch ? t.how.turnTouch : t.how.turnMouse, drawing: <Turn /> },
    { name: t.how.travel, note: t.how.travelNote, drawing: <Travel /> },
    { name: t.how.enter, note: t.how.enterNote, drawing: <Cube size={40} /> },
  ];
  return (
    <ul className="how">
      {steps.map(({ name, note, drawing }) => (
        <li key={name}>
          {drawing}
          <p>
            <strong>{name}</strong>
            {note}
          </p>
        </li>
      ))}
    </ul>
  );
}

/** Lo primero que ve quien llega. Va donde las fichas y no tapa el globo: así se prueba cada cosa mientras se lee. */
export function Welcome({ onStart }: { onStart: () => void }) {
  useEffect(() => {
    const close = (event: KeyboardEvent) => {
      if (event.key !== 'Escape' || document.querySelector('dialog[open]')) return;
      // La maqueta de debajo también se cierra con esta tecla.
      event.stopPropagation();
      onStart();
    };
    addEventListener('keydown', close, true);
    return () => removeEventListener('keydown', close, true);
  }, [onStart]);

  return (
    <section className="card welcome" aria-labelledby="welcome-title">
      <header className="card-head">
        <h1 id="welcome-title">{t.welcome.title}</h1>
        <button type="button" className="close" onClick={onStart} aria-label={t.menu.close}>
          <Cross />
        </button>
      </header>
      <div className="card-body" tabIndex={-1}>
        <p>{t.welcome.what}</p>
        <HowTo />
        <section>
          <h2>{t.welcome.levels}</h2>
          <dl className="signs">
            {LEVELS.map((level) => (
              <div key={level}>
                <dt>
                  <LevelName level={level} />
                </dt>
                <dd>{t.welcome.meaning[level]}</dd>
              </div>
            ))}
          </dl>
        </section>
      </div>
      <footer className="card-foot">
        <button type="button" className="start" onClick={onStart}>
          {t.welcome.start}
        </button>
      </footer>
    </section>
  );
}
