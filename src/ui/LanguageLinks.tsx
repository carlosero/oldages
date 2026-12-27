import type { SyntheticEvent } from 'react';
import { lang, LANGUAGES, pageIn, remember, type Lang } from '../i18n';

/** Abre la misma vista en otro idioma y lo recuerda para la próxima visita. */
export function LanguageLinks() {
  const others = (Object.keys(LANGUAGES) as Lang[]).filter((code) => code !== lang);
  return (
    <div className="languages">
      {others.map((code) => {
        // La vista está en la dirección, y cambia sin volver a pintar este enlace: se lee al tocarlo.
        const aim = (event: SyntheticEvent<HTMLAnchorElement>) => {
          event.currentTarget.href = pageIn(code) + location.hash;
        };
        const choose = (event: SyntheticEvent<HTMLAnchorElement>) => {
          aim(event);
          remember(code);
        };
        return (
          <a key={code} lang={code} hrefLang={code} href={pageIn(code)} onPointerDown={aim} onClick={choose}>
            {LANGUAGES[code]}
          </a>
        );
      })}
    </div>
  );
}
