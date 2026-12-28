import { lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import type { Globe, Insets } from './engine/globe';
import { loadScenes, t } from './i18n';
import { clock, HOME, hrefTo, MYTHS, route as routeStore, startRouter } from './lib/app';
import { canVisit, myths } from './lib/content';
import { useDerived, useStore } from './lib/store';
import { isNew, rememberVisit } from './lib/visit';
import { Cube, VisitMark } from './ui/Visits';
import { About, Visits, WorldList } from './ui/Dialogs';
import { GlobeView } from './ui/GlobeView';
import { COMPACT, LOW, notch, PHONE, useMedia, useSize, useWindowSide } from './ui/hooks';
import { LanguageLinks } from './ui/LanguageLinks';
import { LevelIcon } from './ui/LevelIcon';
import { Reading } from './ui/Reading';
import { SceneLost } from './ui/SceneLost';
import { ActiveWorlds, Timeline } from './ui/Timeline';
import { Welcome } from './ui/Welcome';
import { WorldCard } from './ui/WorldCard';

// La maqueta trae su propio motor y sus textos: solo se descargan al entrar en una.
const SceneView = lazy(async () => {
  try {
    const [view] = await Promise.all([import('./ui/SceneView'), loadScenes()]);
    return view;
  } catch (error) {
    // Sin esto, React quita la página entera y queda en negro.
    console.error(error);
    return { default: SceneLost };
  }
});

export function App() {
  const route = useStore(routeStore);
  const globe = useRef<Globe>(null);
  const band = useRef<HTMLElement>(null);
  const [dialog, setDialog] = useState<'visits' | 'worlds' | 'about' | null>(null);
  const low = useMedia(LOW);
  const narrow = useMedia(COMPACT) || low;
  const phone = useMedia(PHONE);
  const bandSize = useSize(band);
  const windowHeight = useWindowSide('innerHeight');
  const windowWidth = useWindowSide('innerWidth');
  const { world, version, mode, inside, piece } = route;
  const open = world !== null;
  // El globo sigue a la vista mientras carga la maqueta, y después suelta la memoria.
  const [arrived, setArrived] = useState(false);
  if (!inside && arrived) setArrived(false);
  const arrive = useCallback(() => setArrived(true), []);
  const visited = useRef(false);
  visited.current ||= inside;
  const [arrival] = useState(route);
  const [welcome, setWelcome] = useState(isNew);
  // Quien abre un mundo ya empezó, y la ficha necesita el sitio.
  if (welcome && open && route !== arrival) setWelcome(false);
  const start = useCallback(() => setWelcome(false), []);
  const card = open || welcome;
  // Con una ficha abierta la línea de tiempo cede el ancho y se queda sin nombres.
  const compact = narrow || card;

  useEffect(startRouter, []);

  useEffect(() => {
    if (!welcome) rememberVisit();
  }, [welcome]);

  useEffect(() => {
    document.title = world ? `${world.name} · ${t.title}` : t.title;
  }, [world]);

  const insets = useMemo<Insets>(() => {
    if (low) {
      const [left, right] = [notch('left'), notch('right')];
      if (inside || card) return { top: inside ? 44 : 78, right: Math.min(424, windowWidth * 0.44) + Math.max(8, right), bottom: 8, left };
      return { top: 52, right, bottom: bandSize.height / 2, left: left + windowWidth * 0.36 };
    }
    if (inside) return phone ? { top: 56, right: 0, bottom: windowHeight * 0.44, left: 0 } : { top: 40, right: 440, bottom: 40, left: 0 };
    // En un teléfono la bienvenida casi llena la pantalla: el globo espera ya en su sitio, asomado por encima.
    if (phone) return { top: 92, right: 0, bottom: open ? windowHeight * 0.58 : bandSize.height, left: 0 };
    return { top: 20, right: card ? 440 : 0, bottom: card ? 40 : bandSize.height * (narrow ? 1 : 0.62), left: 0 };
  }, [phone, low, narrow, open, card, inside, bandSize.height, windowHeight, windowWidth]);

  const closeDialog = () => setDialog(null);

  return (
    <main className={`app mode-${mode}${card ? ' has-card' : ''}${compact ? ' is-compact' : ''}${inside ? ' is-inside' : ''}`}>
      {welcome && <Welcome onStart={start} />}
      {!(inside && arrived) && <GlobeView insets={insets} globe={globe} here={visited.current} />}
      {inside && world && version && (
        <Suspense fallback={<p className="globe-status is-loading">{t.maquette.loading}</p>}>
          <SceneView world={world} version={version} piece={piece} insets={insets} onArrive={arrive} />
        </Suspense>
      )}

      <header className="masthead" hidden={inside}>
        <a className="wordmark" href={HOME}>
          {t.title}
        </a>
        <nav className="modes" aria-label={t.modes.label}>
          <a href={HOME} aria-current={mode === 'eras' ? 'true' : undefined}>
            {t.modes.eras}
          </a>
          <a href={MYTHS} aria-current={mode === 'myths' ? 'true' : undefined}>
            {t.modes.myths}
          </a>
        </nav>
        <button type="button" className="visit" onClick={() => setDialog('visits')}>
          <Cube size={20} />
          {t.menu.visit}
        </button>
        <div className="menu">
          <button type="button" onClick={() => setDialog('worlds')}>
            <svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true">
              <path d="M4 6.5h1.5M9 6.5h11M4 12h1.5M9 12h11M4 17.5h1.5M9 17.5h11" />
            </svg>
            <span>{t.menu.worlds}</span>
          </button>
          <button type="button" onClick={() => setDialog('about')}>
            <svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true">
              <circle cx="12" cy="12" r="9" />
              <path d="M9.6 9.4a2.5 2.5 0 1 1 3.6 2.4c-.8.4-1.200.9-1.200 1.800M12 16.700v.1" />
            </svg>
            <span>{t.menu.about}</span>
          </button>
        </div>
        <LanguageLinks />
      </header>

      {world && version && !inside && !welcome && (
        <WorldCard world={world} version={version} onPlace={(place, zoom) => globe.current?.flyTo({ ...place, zoom })} />
      )}

      <footer className="band" ref={band} hidden={inside}>
        <Reading />
        {mode === 'eras' ? (
          <>
            {narrow && <ActiveWorlds />}
            <Timeline compact={compact} />
            <Credit />
          </>
        ) : (
          <MythChips open={world?.id ?? null} />
        )}
      </footer>

      {dialog === 'visits' && <Visits onClose={closeDialog} />}
      {dialog === 'worlds' && <WorldList onClose={closeDialog} />}
      {dialog === 'about' && <About onClose={closeDialog} />}
    </main>
  );
}

function MythChips({ open }: { open: string | null }) {
  const list = useRef<HTMLUListElement>(null);
  // En pantallas angostas la lista se desliza: el mito abierto debe quedar a la vista.
  useEffect(() => {
    list.current?.querySelector('[aria-current]')?.scrollIntoView({ block: 'nearest', inline: 'center' });
  }, [open]);
  return (
    <ul className="chips myths" aria-label={t.modes.myths} ref={list}>
      {myths.map((myth) => (
        <li key={myth.id}>
          <a className={`chip is-${myth.level}`} href={hrefTo(myth)} aria-current={myth.id === open ? 'true' : undefined}>
            <LevelIcon level={myth.level} size={11} />
            {myth.name}
            {canVisit(myth) && <VisitMark />}
          </a>
        </li>
      ))}
    </ul>
  );
}

function Credit() {
  const deep = useDerived(clock, ({ years }) => years >= 5e6);
  return (
    <p className="credit">
      {deep ? t.credits.deep : t.credits.recent}. {t.credits.colour}.
    </p>
  );
}
