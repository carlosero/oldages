// Busca datos sensibles en todo lo que se subiría al repositorio público.
//
//     node scripts/check-privacy.mjs            revisa la carpeta
//     node scripts/check-privacy.mjs --staged   revisa lo preparado para el commit
//
// El segundo corre solo antes de cada commit (.githooks/pre-commit) y lo detiene si algo aparece.

import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync } from 'node:fs';
import { basename } from 'node:path';
import { fileURLToPath } from 'node:url';

const RULES = [
  ['correo electrónico', /\b[\w.+-]+@(?!users\.noreply\.github\.com|example\.)[a-z\d-]+(?:\.[a-z\d-]+)*\.[a-z]{2,}\b/gi],
  ['carpeta personal', /(?:\/Users\/|\/home\/|C:\\Users\\)(?!<|\$|\*|usuario\b)[\w.-]+/g],
  ['llave privada', /-----BEGIN [A-Z ]*PRIVATE KEY-----/g],
  ['clave de GitHub', /\b(?:gh[pousr]_[A-Za-z\d]{30,}|github_pat_\w{30,})\b/g],
  ['clave de un servicio', /\b(?:sk-[\w-]{20,}|AKIA[A-Z\d]{16}|AIza[\w-]{35}|xox[abprs]-[\w-]{10,})\b/g],
  ['contraseña o clave escrita', /\b(?:password|passwd|secret|api[_-]?key|token)\b["']?\s*[:=]\s*["'][^"'\s]{8,}["']/gi],
  ['enlace a archivos compartidos', /\bhttps?:\/\/(?:[\w-]+\.)*(?:dropbox\.com|drive\.google\.com|1drv\.ms|mega\.nz|wetransfer\.com)\/\S+/gi],
];
const FORBIDDEN_FILES = /^(?:\.env(?:\..+)?|.+\.(?:pem|key|p12|sqlite|db))$/i;
const BINARY = /\.(?:bin|png|jpe?g|webp|woff2?|glb|ico)$/i;

/** Devuelve lo sospechoso de un texto: qué regla lo encontró, en qué línea y cuál es. */
export function findSensitive(text) {
  const found = [];
  text.split('\n').forEach((line, at) => {
    for (const [rule, pattern] of RULES) {
      for (const match of line.matchAll(pattern)) found.push({ rule, line: at + 1, match: match[0] });
    }
  });
  return found;
}

const git = (...args) => execFileSync('git', args, { maxBuffer: 200e6 });
const names = (output) => [...new Set(output.toString('utf8').split('\0').filter(Boolean))];

/** Lo preparado para el commit puede ser distinto de lo que hay en la carpeta: se lee de donde toca. */
function filesToPublish(staged) {
  if (staged) {
    return names(git('diff', '--cached', '--name-only', '--diff-filter=ACMR', '-z')).map((file) => [file, () => git('show', `:${file}`)]);
  }
  return names(git('ls-files', '-z', '--cached', '--others', '--exclude-standard'))
    .filter((file) => existsSync(file))
    .map((file) => [file, () => readFileSync(file)]);
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const problems = [];
  const files = filesToPublish(process.argv.includes('--staged'));
  for (const [file, read] of files) {
    if (FORBIDDEN_FILES.test(basename(file)) && basename(file) !== '.env.example') problems.push(`${file}: este archivo no debe publicarse`);
    const data = read();
    if (data.length > 20e6) problems.push(`${file}: pesa ${(data.length / 1e6).toFixed(0)} MB`);
    if (BINARY.test(file)) {
      // En una imagen o un modelo solo interesa lo que alguien pudo dejar en sus datos: autor, equipo o carpeta.
      const hit = /\.(?:png|jpe?g|webp|glb)$/i.test(file) && data.toString('latin1').match(/(?:\/Users\/|\/home\/|GPSLatitude|<dc:creator>|Artist\0)[\w .-]{0,40}/);
      if (hit) problems.push(`${file}: guarda datos de quien lo hizo`);
      continue;
    }
    for (const { rule, line, match } of findSensitive(data.toString('utf8'))) problems.push(`${file}:${line}: ${rule}: ${match}`);
  }
  if (problems.length) {
    console.error(`Hay datos que no deberían publicarse:\n  - ${problems.join('\n  - ')}`);
    process.exit(1);
  }
  console.log(`privacidad: ${files.length} archivos revisados, nada sensible`);
}
