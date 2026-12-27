import type { Pack } from '..';
import worlds from '../../generated/en/worlds.json';
import { en } from '../en';

export default { t: en, worlds, scenes: () => import('../../generated/en/scenes.json') } satisfies Pack;
