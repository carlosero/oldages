import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

/** Lo que se le pide al programa que baja los mapas, y cómo contesta. */
const { asked, workers } = vi.hoisted(() => ({
  asked: [] as string[],
  workers: [] as { onmessage: (event: { data: object }) => void; ids: number[] }[],
}));

vi.mock('../src/engine/pack.worker?worker', () => ({
  default: class {
    onmessage = () => {};
    ids: number[] = [];
    constructor() {
      workers.push(this);
    }
    postMessage({ id, url }: { id: number; url: string }) {
      this.ids.push(id);
      asked.push(new URL(url).pathname);
    }
    terminate() {}
  },
}));

const { MapStore } = await import('../src/engine/maps');

describe('mapas que no llegan', () => {
  const network = new EventTarget();
  const fail = () => workers.at(-1)!.onmessage({ data: { id: workers.at(-1)!.ids.at(-1)!, error: 'sin red' } });
  const arrive = () => workers.at(-1)!.onmessage({ data: { id: workers.at(-1)!.ids.at(-1)!, pack: {} } });

  beforeEach(() => {
    vi.useFakeTimers();
    vi.stubGlobal('addEventListener', network.addEventListener.bind(network));
    vi.spyOn(console, 'warn').mockImplementation(() => {});
    asked.length = 0;
  });
  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });

  it('se piden otra vez, cada vez más espaciados, y al final se avisa una sola vez', () => {
    const [changed, gaveUp] = [vi.fn(), vi.fn()];
    const maps = new MapStore('https://ejemplo.test/maps/', '1', changed, gaveUp);
    maps.want(['now/2k']);
    for (const wait of [1000, 4000, 10000]) {
      const before = asked.length;
      fail();
      vi.advanceTimersByTime(wait - 1);
      expect(asked).toHaveLength(before);
      vi.advanceTimersByTime(1);
      expect(asked).toHaveLength(before + 1);
    }
    expect(gaveUp).not.toHaveBeenCalled();
    fail();
    vi.advanceTimersByTime(60000);
    expect(asked).toHaveLength(4);
    expect(gaveUp).toHaveBeenCalledTimes(1);

    network.dispatchEvent(new Event('online'));
    expect(asked).toHaveLength(5);
    arrive();
    expect(changed).toHaveBeenCalledWith('now/2k');
    expect(maps.has('now/2k')).toBe(true);
    maps.dispose();
  });

  it('al cerrar el globo no se pide nada más', () => {
    const maps = new MapStore('https://ejemplo.test/maps/', '1', vi.fn(), vi.fn());
    maps.want(['now/2k']);
    fail();
    maps.dispose();
    vi.advanceTimersByTime(60000);
    network.dispatchEvent(new Event('online'));
    expect(asked).toHaveLength(1);
  });
});
