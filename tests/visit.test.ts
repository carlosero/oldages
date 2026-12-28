import { afterEach, expect, it, vi } from 'vitest';
import { isNew, rememberVisit } from '../src/lib/visit';

afterEach(() => vi.unstubAllGlobals());

it('la bienvenida sale solo la primera vez', () => {
  const saved = new Map<string, string>();
  vi.stubGlobal('localStorage', { getItem: (key: string) => saved.get(key) ?? null, setItem: (key: string, value: string) => saved.set(key, value) });
  expect(isNew()).toBe(true);
  rememberVisit();
  expect(isNew()).toBe(false);
});

it('si el navegador no deja guardar, sale siempre y no falla nada', () => {
  const refuse = () => {
    throw new Error('sin permiso');
  };
  vi.stubGlobal('localStorage', { getItem: refuse, setItem: refuse });
  expect(rememberVisit).not.toThrow();
  expect(isNew()).toBe(true);
});
