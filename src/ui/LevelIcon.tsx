import { t } from '../i18n';
import type { Level } from '../lib/content';

/** Cada nivel tiene su forma, para no depender del color. El relato es un rombo: es otra clase de cosa. */
export function LevelIcon({ level, size = 12 }: { level: Level; size?: number }) {
  return (
    <svg className={`level-icon is-${level}`} viewBox="0 0 12 12" width={size} height={size} aria-hidden="true">
      {level === 'comprobado' && <circle cx="6" cy="6" r="5" fill="currentColor" />}
      {level === 'posible' && (
        <>
          <circle cx="6" cy="6" r="4.25" fill="none" stroke="currentColor" strokeWidth="1.5" />
          <path d="M6 1.75a4.25 4.25 0 0 0 0 8.5z" fill="currentColor" />
        </>
      )}
      {level === 'especulativo' && (
        <circle cx="6" cy="6" r="4.25" fill="none" stroke="currentColor" strokeWidth="1.6" strokeDasharray="2.4 2.05" />
      )}
      {level === 'relato' && <path d="M6 .5 11.5 6 6 11.5.5 6z" fill="currentColor" />}
    </svg>
  );
}

export function LevelName({ level }: { level: Level }) {
  return (
    <span className={`level-name is-${level}`}>
      <LevelIcon level={level} />
      {t.levels[level]}
    </span>
  );
}
