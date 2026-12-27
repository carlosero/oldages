import { fetchPack } from './pack';

self.onmessage = async ({ data }: MessageEvent<{ id: number; url: string }>) => {
  try {
    const pack = await fetchPack(data.url);
    const buffers = Object.values(pack).map((plane) => plane.data.buffer);
    self.postMessage({ id: data.id, pack }, { transfer: buffers });
  } catch (error) {
    self.postMessage({ id: data.id, error: String(error) });
  }
};
