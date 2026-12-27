import { hrefTo } from '../lib/app';
import { findWorld, type Block, type Inline, type Note, type Table } from '../lib/content';

const capital = (text: string) => text.replace(/^([\s«¿¡(]*)(\p{Ll})/u, (_, before, letter) => before + letter.toUpperCase());

/** Texto del compendio, con sus enlaces a fuentes y a otros mundos. */
export function RichText({ content, sentence }: { content: Inline[]; sentence?: boolean }) {
  return content.map((part, at) => {
    const show = (text: string) => (sentence && at === 0 ? capital(text) : text);
    if (typeof part === 'string') return show(part);
    if ('href' in part) {
      return (
        <a key={at} href={part.href} target="_blank" rel="noopener noreferrer">
          {show(part.text)}
        </a>
      );
    }
    if ('world' in part) {
      const world = findWorld(part.world);
      if (!world) return part.text;
      return (
        <a key={at} className="world-link" href={hrefTo(world)}>
          {world.name}
        </a>
      );
    }
    return 'strong' in part ? <strong key={at}>{show(part.text)}</strong> : <em key={at}>{show(part.text)}</em>;
  });
}

export function NoteView({ note, heading: Heading = 'h2' }: { note: Note; heading?: 'h2' | 'h4' }) {
  return (
    <section className="note">
      {note.label && <Heading>{note.label}</Heading>}
      {note.text.length > 0 && (
        <p>
          <RichText content={note.text} sentence />
        </p>
      )}
      {note.items && (
        <ul>
          {note.items.map((item, at) => (
            <li key={at}>
              <RichText content={item} />
            </li>
          ))}
        </ul>
      )}
      {note.table && <TableView table={note.table} />}
    </section>
  );
}

export function BlockView({ block }: { block: Block }) {
  if (block.kind === 'note') return <NoteView note={block} heading="h4" />;
  if (block.kind === 'text') {
    return (
      <p>
        <RichText content={block.text} />
      </p>
    );
  }
  return <TableView table={block} />;
}

export function TableView({ table }: { table: Table }) {
  return (
    <div className="table-scroll" tabIndex={0}>
      <table>
        <thead>
          <tr>
            {table.head.map((cell, at) => (
              <th key={at} scope="col">
                <RichText content={cell} />
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {table.rows.map((row, at) => (
            <tr key={at}>
              {row.map((cell, column) => (
                <td key={column}>
                  <RichText content={cell} />
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
