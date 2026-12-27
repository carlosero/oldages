import type { Pack } from '..';
import worlds from '../../generated/es/worlds.json';
import { es } from '../es';

export default { t: es, worlds, scenes: () => import('../../generated/es/scenes.json') } satisfies Pack;
