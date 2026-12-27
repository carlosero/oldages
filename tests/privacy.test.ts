import { describe, expect, it } from 'vitest';
import { findSensitive } from '../scripts/check-privacy.mjs';

// Las muestras se arman por partes para que el propio guardián no las marque en este archivo.
const join = (...parts: string[]) => parts.join('');

describe('guardián de privacidad', () => {
  it.each([
    ['correo electrónico', join('escríbeme a ana', '@', 'correo.com')],
    ['carpeta personal', join('/Us', 'ers/ana/proyecto')],
    ['clave de GitHub', join('gh', 'p_', 'a1'.repeat(18))],
    ['clave de un servicio', join('s', 'k-', 'ab12'.repeat(8))],
    ['contraseña o clave escrita', join('pass', 'word = "', 'muysecreta1"')],
    ['enlace a archivos compartidos', join('https://www.drop', 'box.com/s/abc123/archivo.pdf')],
    ['llave privada', join('-----BEGIN RSA PRIV', 'ATE KEY-----')],
  ])('encuentra: %s', (rule, text) => {
    expect(findSensitive(`línea limpia\n${text}`)).toEqual([expect.objectContaining({ rule, line: 2 })]);
  });

  it('deja pasar lo normal', () => {
    const fine = [
      '2349502+carlosero@users.noreply.github.com',
      'import x from "@vitejs/plugin-react"',
      'https://doi.org/10.1073/pnas.2202530119',
      'const token = /\\[([^\\]]+)\\]/g;',
    ];
    expect(findSensitive(fine.join('\n'))).toEqual([]);
  });
});
