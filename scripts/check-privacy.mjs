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
  ['carpeta personal', /(?:\/Users\/|\/home\/|\/Volumes\/|C:(?:\\{1,2}|\/)Users(?:\\{1,2}|\/))(?!<|\$|\*|usuario\b)[\w.-]+/g],
  ['llave privada', /-----BEGIN [A-Z ]*PRIVATE KEY(?: BLOCK)?-----/g],
  ['clave de GitHub', /\b(?:gh[pousr]_[A-Za-z\d]{30,}|github_pat_\w{30,})\b/g],
  ['clave de un servicio', /\b(?:sk-[\w-]{20,}|[sr]k_live_\w{16,}|AKIA[A-Z\d]{16}|AIza[\w-]{35}|xox[abprs]-[\w-]{10,}|npm_[A-Za-z\d]{30,}|hf_[A-Za-z\d]{30,}|glpat-[\w-]{20,}|GOCSPX-[\w-]{20,}|eyJ[\w-]{10,}\.eyJ[\w-]{10,}\.[\w-]{10,})\b/g],
  ['contraseña o clave escrita', /(?:password|passwd|secret|api[_-]?key|token|contraseña)["'`]?\s*[:=]\s*["'`][^"'`\s]{8,}["'`]/gi],
  ['contraseña o clave escrita', /^\s*(?:export\s+)?[\w.-]*(?:password|passwd|secret|api[_-]?key|access[_-]?key|token)\s*[:=]\s*[\w+/=.-]{8,}\s*$/gi],
  ['enlace a archivos compartidos', /\bhttps?:\/\/(?:[\w-]+\.)*(?:dropbox\.com|dropboxusercontent\.com|(?:drive|docs)\.google\.com|1drv\.ms|onedrive\.live\.com|mega\.nz|wetransfer\.com|we\.tl|hooks\.slack\.com|discord\.com\/api\/webhooks)\/\S+/gi],
];
const FORBIDDEN_FILES = /^(?:\.env(?:\..+)?|\.npmrc|\.netrc|id_(?:rsa|ecdsa|ed25519)|.+\.(?:env|pem|key|p12|pfx|sqlite3?|db))$/i;
const BINARY = /\.(?:bin|png|jpe?g|webp|woff2?|glb|ico)$/i;

/** Trozos de una imagen donde un teléfono o un programa deja sus datos: fecha, equipo, autor, sitio o carpeta. */
export function imageNotes(data) {
  const at = (from, to) => data.toString('latin1', from, to);
  const found = [];
  if (at(1, 4) === 'PNG') {
    for (let p = 8; p + 8 <= data.length; p += 12 + data.readUInt32BE(p)) if (/^(?:tEXt|zTXt|iTXt|eXIf|tIME)$/.test(at(p + 4, p + 8))) found.push(at(p + 4, p + 8));
  } else if (at(0, 4) === 'RIFF' && at(8, 12) === 'WEBP') {
    for (let p = 12; p + 8 <= data.length; p += 8 + data.readUInt32LE(p + 4) + (data.readUInt32LE(p + 4) & 1)) if (/^(?:EXIF|XMP )$/.test(at(p, p + 4))) found.push(at(p, p + 4));
  } else if (data[0] === 0xff && data[1] === 0xd8) {
    for (let p = 2; p + 4 <= data.length && data[p] === 0xff && data[p + 1] !== 0xda; p += 2 + data.readUInt16BE(p + 2)) if ([0xe1, 0xed, 0xfe].includes(data[p + 1])) found.push(at(p + 4, p + 8));
  }
  return found;
}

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
  const staged = process.argv.includes('--staged');
  const files = filesToPublish(staged);
  // La firma del commit también se publica. Solo avisa: quien colabora puede querer firmar con su correo.
  for (const who of staged ? ['GIT_AUTHOR_IDENT', 'GIT_COMMITTER_IDENT'] : []) {
    if (!/<[^>]+@users\.noreply\.github\.com>/.test(git('var', who).toString())) console.warn(`aviso: ${who} lleva un correo que quedará a la vista de todos`);
  }
  for (const [file, read] of files) {
    if (FORBIDDEN_FILES.test(basename(file)) && basename(file) !== '.env.example') problems.push(`${file}: este archivo no debe publicarse`);
    const data = read();
    if (data.length > 20e6) problems.push(`${file}: pesa ${(data.length / 1e6).toFixed(0)} MB`);
    if (BINARY.test(file)) {
      // En una imagen o un modelo solo interesa lo que alguien pudo dejar en sus datos: autor, equipo, sitio o carpeta.
      const hit = imageNotes(data).length || (/\.glb$/i.test(file) && /\/Users\/|\/home\//.test(data.toString('latin1')));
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
