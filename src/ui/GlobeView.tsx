import { useEffect, useLayoutEffect, useMemo, useRef, useState, type RefObject } from 'react';
import { Globe, type Insets, type Marker } from '../engine/globe';
import { siteUrl, t } from '../i18n';
import { activeIds, clock, go, hrefTo, insideHref, manifest, route as routeStore, type Route } from '../lib/app';
import { eras, myths, placeOf, type Level } from '../lib/content';
import { useDerived, useStore } from '../lib/store';
import { useFontsReady } from './hooks';
import { VisitMark } from './Visits';
import { LevelIcon } from './LevelIcon';

interface Pin {
  key: string;
  lat: number;
  lon: number;
  label: string;
  level: Level;
  href?: string;
  main?: boolean;
  /** Dirección de su maqueta, si tiene. */
  inside?: string;
}

const ANYWHERE = { lat: 12, lon: 20 };

/** Lugares que se marcan en el globo según lo que esté abierto. */
function pinsFor(route: Route, active: string): Pin[] {
  const { world, version, mode } = route;
  if (world && version) {
    const place = placeOf(world, version);
    const inside = insideHref(world, version);
    const spots = (world.spots ?? []).filter((spot) => !spot.version || spot.version === version.id);
    return [
      ...(place ? [{ key: 'main', ...place, label: place.name, level: version.level, main: true, ...(version.maquette && { inside, href: inside }) }] : []),
      ...spots.map((spot) => ({ key: spot.name, lat: spot.lat, lon: spot.lon, label: spot.name, level: spot.level })),
    ];
  }
  const shown = mode === 'myths' ? myths : eras.filter((era) => active.split(',').includes(era.id));
  const taken = new Set<string>();
  return shown.flatMap((item) => {
    // Dos mundos pueden contarse en el mismo sitio: el segundo se marca en otra de sus versiones.
    const where = item.versions
      .map((option) => ({ option, place: placeOf(item, option) }))
      .find(({ place }) => place && !taken.has(`${place.lat},${place.lon}`));
    if (!where?.place) return [];
    const { option, place } = where;
    taken.add(`${place.lat},${place.lon}`);
    return [{ key: item.id, lat: place.lat, lon: place.lon, label: item.name, level: item.level, href: hrefTo(item, option), main: true, ...(option.maquette && { inside: insideHref(item, option) }) }];
  });
}

interface Props {
  insets: Insets;
  globe: RefObject<Globe | null>;
  /** Al volver de una maqueta el globo aparece ya sobre el lugar, sin viajar hasta él. */
  here: boolean;
}

export function GlobeView({ insets, globe, here }: Props) {
  const holder = useRef<HTMLDivElement>(null);
  const pinBox = useRef<HTMLDivElement>(null);
  const [status, setStatus] = useState<'loading' | 'ready' | 'failed' | 'offline'>('loading');
  const route = useStore(routeStore);
  const active = useDerived(clock, ({ years }) => activeIds(years));
  const pins = useMemo(() => pinsFor(route, active), [route, active]);
  const fontsReady = useFontsReady();
  const latestInsets = useRef(insets);
  latestInsets.current = insets;
  const [start] = useState(() => {
    const { world, version } = routeStore.get();
    const place = here && world && version && placeOf(world, version);
    return place ? { ...place, zoom: world.zoom } : { ...ANYWHERE, zoom: 1 };
  });

  useEffect(() => {
    const canvas = document.createElement('canvas');
    canvas.setAttribute('role', 'img');
    canvas.setAttribute('aria-label', t.globe.label);
    holder.current!.prepend(canvas);

    let engine: Globe;
    try {
      engine = new Globe(canvas, {
        base: siteUrl('maps/'),
        start,
        onManifest: manifest.set,
        onReady: () => setStatus('ready'),
        onError: (error) => {
          console.error(error);
          setStatus('offline');
        },
      });
    } catch (error) {
      console.error(error);
      canvas.remove();
      setStatus('failed');
      return;
    }
    globe.current = engine;
    if (import.meta.env.DEV) Object.assign(window, { globe: engine });
    engine.setInsets(latestInsets.current, true);

    const update = () => {
      const { years, goal } = clock.get();
      if (routeStore.get().mode === 'myths') engine.setYears(0, 0);
      else engine.setYears(years, goal);
    };
    update();
    const stops = [clock.subscribe(update), routeStore.subscribe(update)];
    return () => {
      for (const stop of stops) stop();
      engine.dispose();
      canvas.remove();
      globe.current = null;
    };
  }, [globe, start]);

  useLayoutEffect(() => globe.current?.setInsets(insets), [globe, insets]);

  useEffect(() => {
    const { world, version, mode, inside } = route;
    globe.current?.setMyth(mode === 'myths');
    // Mientras se carga la maqueta, el globo se acerca al lugar.
    if (world && version) globe.current?.flyTo({ ...(placeOf(world, version) ?? ANYWHERE), zoom: inside ? 5 : world.zoom });
    else globe.current?.stepBack();
  }, [globe, route]);

  useLayoutEffect(() => {
    const elements = [...(pinBox.current?.children ?? [])] as HTMLElement[];
    const markers: Marker[] = pins.map((pin, at) => ({
      lat: pin.lat,
      lon: pin.lon,
      element: elements[at],
      label: elements[at].querySelector<HTMLElement>('.pin-label'),
      main: pin.main ?? false,
      // Si ya se está entrando, el globo llega al tope él solo: volver a entrar perdería la pieza elegida.
      dive: pin.inside && !route.inside ? () => go(pin.inside!) : undefined,
    }));
    globe.current?.setMarkers(markers);
  }, [globe, pins, route.inside, status, fontsReady]);

  return (
    <div className="globe" ref={holder}>
      <div className="pins" ref={pinBox}>
        {pins.map((pin) => {
          const inside = (
            <>
              <LevelIcon level={pin.level} size={pin.main ? 14 : 10} />
              <span className="pin-label">
                {pin.label}
                {pin.inside && <VisitMark />}
              </span>
            </>
          );
          return (
            <div key={pin.key} className={`pin is-${pin.level}${pin.main ? ' is-main' : ''}`}>
              {pin.href ? (
                <a href={pin.href}>{inside}</a>
              ) : (
                <button type="button" onClick={() => globe.current?.flyTo({ lat: pin.lat, lon: pin.lon, zoom: 3.2 })}>
                  {inside}
                </button>
              )}
            </div>
          );
        })}
      </div>
      {status !== 'ready' && (
        <p className={`globe-status is-${status}`} role="status">
          {t.globe[status]}
        </p>
      )}
    </div>
  );
}
