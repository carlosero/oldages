import { ClampToEdgeWrapping, DataTexture, HalfFloatType, LinearFilter, RedFormat, RepeatWrapping } from 'three';
import type { Manifest } from './moment';
import type { Pack } from './pack';
import PackWorker from './pack.worker?worker';

export type TextureSet = Record<string, DataTexture>;

const PARALLEL = 4;
const KEEP = 48;
/** Milisegundos que se espera antes de pedir otra vez un mapa que no llegó. Después se deja, hasta que vuelva la red. */
const WAITS = [1000, 4000, 10000];

/** Pide los mapas, los convierte en texturas y guarda los más recientes. */
export class MapStore {
  private readonly worker = new PackWorker();
  private readonly loaded = new Map<string, TextureSet>();
  private readonly loading = new Map<number, string>();
  private readonly failures = new Map<string, number>();
  private readonly resting = new Set<string>();
  private readonly listeners = new AbortController();
  private readonly pinned = new Set<string>();
  private wanted: string[] = [];
  private background: string[] = [];
  private nextId = 1;

  constructor(
    private readonly base: string,
    private readonly version: string,
    private readonly onChange: (name: string) => void,
    /** Un mapa falló todas las veces. */
    private readonly onGiveUp: (error: unknown) => void,
  ) {
    addEventListener(
      'online',
      () => {
        this.failures.clear();
        this.resting.clear();
        this.pump();
      },
      { signal: this.listeners.signal },
    );
    this.worker.onmessage = ({ data }: MessageEvent<{ id: number; pack?: Pack; error?: string }>) => {
      const name = this.loading.get(data.id);
      this.loading.delete(data.id);
      if (name && data.pack) {
        this.loaded.set(name, toTextures(data.pack));
        this.failures.delete(name);
        this.evict();
        this.onChange(name);
      } else if (name) {
        const failed = this.failures.get(name) ?? 0;
        this.failures.set(name, failed + 1);
        console.warn(`No se pudo cargar el mapa ${name}`, data.error);
        if (failed < WAITS.length) {
          this.resting.add(name);
          setTimeout(() => {
            this.resting.delete(name);
            if (!this.listeners.signal.aborted) this.pump();
          }, WAITS[failed]);
        } else this.onGiveUp(new Error(`No llegó el mapa ${name}`));
      }
      this.pump();
    };
  }

  static async manifest(base: string): Promise<Manifest> {
    const response = await fetch(new URL('manifest.json', base), { cache: 'no-cache' });
    if (!response.ok) throw new Error(`${response.status} al pedir la lista de mapas`);
    return response.json();
  }

  has = (name: string) => this.loaded.has(name);

  get(name: string): TextureSet | undefined {
    const found = this.loaded.get(name);
    if (found) {
      // Al volver a guardarlo pasa al final: los primeros son los que se descartan.
      this.loaded.delete(name);
      this.loaded.set(name, found);
    }
    return found;
  }

  /** Lo que hace falta ahora mismo. Reemplaza lo pedido antes que aún no empezó. */
  want(names: string[]) {
    this.wanted = names;
    this.pump();
  }

  /** Lo que conviene tener a mano cuando no haya nada más urgente. */
  prefetch(names: string[]) {
    this.background.push(...names);
    this.pump();
  }

  /** Mapas que nunca se descartan. */
  pin(...names: string[]) {
    for (const name of names) this.pinned.add(name);
  }

  dispose() {
    this.listeners.abort();
    this.worker.terminate();
    for (const set of this.loaded.values()) disposeSet(set);
    this.loaded.clear();
  }

  private pump() {
    const busy = new Set(this.loading.values());
    const missing = (name: string) => !this.loaded.has(name) && !busy.has(name) && !this.resting.has(name) && (this.failures.get(name) ?? 0) <= WAITS.length;
    while (this.loading.size < PARALLEL) {
      let name = this.wanted.find(missing);
      if (!name) {
        // Lo de fondo va de uno en uno, para no estorbar a lo que se pida después.
        if (this.loading.size > 0) return;
        do name = this.background.shift();
        while (name && !missing(name));
      }
      if (!name) return;
      const id = this.nextId++;
      this.loading.set(id, name);
      busy.add(name);
      this.worker.postMessage({ id, url: new URL(`${name}.bin?v=${this.version}`, this.base).href });
    }
  }

  private evict() {
    for (const [name, set] of this.loaded) {
      if (this.loaded.size <= KEEP) return;
      if (this.pinned.has(name) || this.wanted.includes(name)) continue;
      disposeSet(set);
      this.loaded.delete(name);
    }
  }
}

function toTextures(pack: Pack): TextureSet {
  const set: TextureSet = {};
  for (const [name, plane] of Object.entries(pack)) {
    const texture = new DataTexture(plane.data, plane.width, plane.height, RedFormat, HalfFloatType);
    texture.minFilter = texture.magFilter = LinearFilter;
    texture.wrapS = RepeatWrapping;
    texture.wrapT = ClampToEdgeWrapping;
    texture.needsUpdate = true;
    set[name] = texture;
  }
  return set;
}

function disposeSet(set: TextureSet) {
  for (const texture of Object.values(set)) texture.dispose();
}
