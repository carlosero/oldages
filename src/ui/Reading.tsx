import { DEEP_START, ICE_LIMIT, seaLevelAt } from '../engine/moment';
import { t } from '../i18n';
import { clock, manifest as manifestStore, route } from '../lib/app';
import { useStore } from '../lib/store';
import { formatAgo, formatCalendar, formatNumber, periodAt, usesCalendar } from '../lib/time';

/** Desde esta fecha los continentes ya se reconocen casi en su lugar. */
const FAMILIAR = 25e6;

/** La fecha que se está viendo y qué tiene de distinto ese mapa. */
export function Reading() {
  const { years } = useStore(clock);
  const manifest = useStore(manifestStore);
  const { mode } = useStore(route);

  if (mode === 'myths') {
    return (
      <div className="reading">
        <p className="reading-date">{t.reading.myth}</p>
        <p className="reading-note">{t.reading.mythNote}</p>
      </div>
    );
  }

  const sea = manifest ? seaLevelAt(years, manifest) : null;
  const metres = sea === null ? 0 : Math.round(Math.abs(sea));
  let note = '';
  let extra = '';
  if (years >= DEEP_START) note = (years > FAMILIAR ? t.reading.deep : t.reading.deepNear)(periodAt(years) ?? '');
  else if (years > ICE_LIMIT) note = t.reading.noSea;
  else if (sea !== null) {
    if (metres < 2) note = t.reading.seaSame;
    else note = (sea < 0 ? t.reading.seaLower : t.reading.seaHigher)(formatNumber(metres));
    if (sea < -20) extra = t.reading.coast;
  }

  const calendar = usesCalendar(years);
  return (
    <div className="reading">
      <p className="reading-date">
        {calendar ? formatCalendar(years) : t.reading.ago(formatAgo(years))}
        {calendar && <span className="reading-ago">{formatAgo(years)}</span>}
      </p>
      <p className="reading-note">
        {note}
        {extra && <span className="reading-coast">{extra}</span>}
      </p>
    </div>
  );
}
