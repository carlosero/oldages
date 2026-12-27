/** Lector de los mapas que escribe pipeline/pack.py. */

export interface Plane {
  width: number;
  height: number;
  /** Valores en coma flotante de 16 bits, listos para subir a la tarjeta gráfica. */
  data: Uint16Array<ArrayBuffer>;
}

export type Pack = Record<string, Plane>;

interface PlaneMeta {
  name: string;
  w: number;
  h: number;
  kind: 'sqrt16' | 'lin16';
  scale: number;
}

const floatView = new Float32Array(1);
const intView = new Uint32Array(floatView.buffer);

export function toHalf(value: number): number {
  floatView[0] = value;
  const bits = intView[0];
  const sign = (bits >>> 16) & 0x8000;
  const exponent = ((bits >>> 23) & 0xff) - 112;
  const mantissa = bits & 0x7fffff;
  if (exponent <= 0) {
    if (exponent < -10) return sign;
    return sign | ((mantissa | 0x800000) >>> (14 - exponent));
  }
  if (exponent >= 31) return sign | 0x7bff;
  return sign | (exponent << 10) | (mantissa >>> 13);
}

function decode(meta: PlaneMeta, bytes: Uint8Array): Plane {
  const { w, h, scale } = meta;
  const size = w * h;
  const coded = new Int16Array(size);
  const data = new Uint16Array(size);

  // Los valores se repiten mucho: se convierte cada uno una sola vez.
  const known = new Int32Array(65536).fill(-1);
  const convert = (code: number) => {
    const slot = code + 32768;
    if (known[slot] < 0) {
      const value = code / scale;
      known[slot] = toHalf(meta.kind === 'sqrt16' ? Math.sign(value) * value * value : value);
    }
    return known[slot];
  };

  for (let y = 0, i = 0; y < h; y++) {
    for (let x = 0; x < w; x++, i++) {
      const zigzag = bytes[i] | (bytes[size + i] << 8);
      const residual = zigzag & 1 ? -((zigzag + 1) >> 1) : zigzag >> 1;
      const left = x ? coded[i - 1] : 0;
      const up = y ? coded[i - w] : 0;
      const diagonal = x && y ? coded[i - w - 1] : 0;
      const code = residual + left + up - diagonal;
      coded[i] = code;
      data[i] = convert(code);
    }
  }
  return { width: w, height: h, data };
}

export function unpack(buffer: ArrayBuffer): Pack {
  const view = new DataView(buffer);
  const headerSize = view.getUint32(0, true);
  const header = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, 4, headerSize))) as {
    planes: PlaneMeta[];
  };
  const pack: Pack = {};
  let offset = 4 + headerSize;
  for (const meta of header.planes) {
    const length = meta.w * meta.h * 2;
    pack[meta.name] = decode(meta, new Uint8Array(buffer, offset, length));
    offset += length;
  }
  return pack;
}

export async function fetchPack(url: string): Promise<Pack> {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${response.status} al pedir ${url}`);
  const body = await response.arrayBuffer();
  const start = new Uint8Array(body, 0, 2);
  // Algunos servidores ya lo entregan descomprimido.
  if (start[0] !== 0x1f || start[1] !== 0x8b) return unpack(body);
  const inflated = new Blob([body]).stream().pipeThrough(new DecompressionStream('gzip'));
  return unpack(await new Response(inflated).arrayBuffer());
}
