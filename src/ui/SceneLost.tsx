import { useEffect } from 'react';
import { t } from '../i18n';
import { hrefTo } from '../lib/app';
import type { Version, World } from '../lib/content';
import { Arrow } from './Arrow';

interface Props {
  world: World;
  version: Version;
  onArrive: () => void;
}

/**
 * Se ve cuando no llega el motor de las maquetas o sus textos: por falta de red, o porque se publicó otra versión
 * del sitio con la página abierta. El navegador puede recordar el fallo, así que para probar otra vez se recarga.
 */
export function SceneLost({ world, version, onArrive }: Props) {
  useEffect(onArrive, [onArrive]);
  return (
    <>
      <div className="globe-status lost" role="alert">
        <p>{t.maquette.offline}</p>
        <button type="button" onClick={() => location.reload()}>
          {t.maquette.reload}
        </button>
      </div>
      <a className="way-back" href={hrefTo(world, version)}>
        <Arrow />
        {t.maquette.back}
      </a>
    </>
  );
}
