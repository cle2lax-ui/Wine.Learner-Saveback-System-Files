
// BLIND TASTING NOTES — Google Form + Google Sheets edition
// WSET Level 4 Systematic Approach to Tasting Wine
//
// ONE-TIME SETUP (from a computer):
//   1. Create a new blank Google Sheet (sheets.new). Name it "Blind Tasting Notes".
//   2. Extensions › Apps Script. Delete the sample code, paste this whole file, click Save.
//   3. In the function list choose  setup  and click Run. Approve the permissions
//      (Google warns because it is your own unverified script: Advanced › Go to project).
//   4. Deploy the Entry app: Deploy › New deployment › gear icon › Web app.
//      Execute as: Me · Who has access: Only myself › Deploy. Copy the Web app URL.
//   5. Open that URL once on the computer (this links the Sheet to the app), then open it on
//      your phone / iPad and Share › Add to Home Screen. The app has two tabs: Entry and Summary.
//      (Add ?view=summary to the URL to open straight to the Summary.)
//
// After setup: enter wines in the Entry app (the Google Form still works as a backup). Every save
// lands in "Tasting Log" and the "Summary" tab redraws itself. Filter / sort with the drop-downs
// at the top of the Summary. Print or email via the "Blind Tasting" menu › Export Summary PDF.
//
// Changing this script later: paste the new version, Save, then Deploy › Manage deployments ›
// pencil › Version: New version › Deploy. The app URL stays the same.


// ---------------------------------------------------------------- design tokens
const C = {
  SIG: '#6D1A36', GOLD: '#926C31', INK: '#262126', MUTED: '#6E6068', LINE: '#E7DECF',
  RULE: '#CDBFAA', PAPER: '#FBF9F4', WHITE: '#FFFFFF', GREEN: '#DCEBD5', PINK: '#F4D3D3',
  SERIF: 'Playfair Display', SANS: 'Archivo',
};
const SWATCH = {
  'Lemon-Green': '#D6DC7A', 'Lemon': '#F1E27E', 'Gold': '#E2B64A', 'Amber': '#C98A2E',
  'Pink': '#F2B3C1', 'Pink-Orange': '#F0A27F', 'Orange': '#E5843C', 'Purple': '#4E1A45',
  'Ruby': '#8C1C33', 'Garnet': '#772331', 'Tawny': '#9C5530', 'Brown': '#6E4325',
};

// ---------------------------------------------------------------- SAT scales (Title Case)
const L = {
  clarity: ['Clear', 'Hazy (Faulty?)'],
  appInt: ['Pale', 'Medium', 'Deep'],
  type: ['White', 'Rosé', 'Red'],
  white: ['Lemon-Green', 'Lemon', 'Gold', 'Amber', 'Brown'],
  rose: ['Pink', 'Pink-Orange', 'Orange'],
  red: ['Purple', 'Ruby', 'Garnet', 'Tawny', 'Brown'],
  condition: ['Clean', 'Unclean (Faulty?)'],
  intensity: ['Light', 'Medium(-)', 'Medium', 'Medium(+)', 'Pronounced'],
  development: ['Youthful', 'Developing', 'Fully Developed'],
  sweetness: ['Dry', 'Off-Dry', 'Medium-Dry', 'Medium-Sweet', 'Sweet', 'Luscious'],
  five: ['Low', 'Medium(-)', 'Medium', 'Medium(+)', 'High'],
  alcohol: ['Low', 'Medium', 'High'],
  body: ['Light', 'Medium(-)', 'Medium', 'Medium(+)', 'Full'],
  finish: ['Short', 'Medium(-)', 'Medium', 'Medium(+)', 'Long'],
  quality: ['Faulty', 'Poor', 'Acceptable', 'Good', 'Very Good', 'Outstanding'],
  aging: ['Suitable', 'Not Suitable'],
  blic: ['Balance', 'Length', 'Intensity', 'Complexity'],
};
L.colorAll = ['Lemon-Green', 'Lemon', 'Gold', 'Amber', 'Pink', 'Pink-Orange', 'Orange',
              'Purple', 'Ruby', 'Garnet', 'Tawny', 'Brown'];

// ---------------------------------------------------------------- Form questions = Tasting Log columns
// key, title (becomes the column header), kind, list, help
const Q = [
  { key: 'date', title: 'Tasting Date', kind: 'date', req: true },
  { key: 'wineNo', title: 'Wine #', kind: 'int', req: true, help: 'Number of the wine for the night: 1, 2, 3 …' },
  { page: 'Appearance', help: 'Clarity, intensity and color, then anything else the glass shows.' },
  { key: 'clarity', title: 'Clarity', kind: 'mc', list: L.clarity },
  { key: 'appInt', title: 'Appearance Intensity', kind: 'mc', list: L.appInt },
  { key: 'appNotes', title: 'Appearance Notes', kind: 'para', help: 'e.g. legs / tears, deposit, pétillance, bubbles, rim variation' },
  { key: 'type', title: 'Wine Type', kind: 'branch', list: L.type, help: 'Picks which color scale comes next.' },
  { page: 'Color — White', id: 'pWhite', goTo: 'pNose' },
  { key: 'colorWhite', title: 'Color — White', kind: 'mc', list: L.white },
  { page: 'Color — Rosé', id: 'pRose', goTo: 'pNose' },
  { key: 'colorRose', title: 'Color — Rosé', kind: 'mc', list: L.rose },
  { page: 'Color — Red', id: 'pRed', goTo: 'pNose' },
  { key: 'colorRed', title: 'Color — Red', kind: 'mc', list: L.red },
  { page: 'Nose', id: 'pNose', help: 'Condition, intensity and development, then the aromas — primary, secondary, tertiary.' },
  { key: 'condition', title: 'Condition', kind: 'mc', list: L.condition },
  { key: 'noseInt', title: 'Nose Intensity', kind: 'mc', list: L.intensity },
  { key: 'development', title: 'Development', kind: 'mc', list: L.development },
  { key: 'aromas', title: 'Aromas', kind: 'para', help: 'Primary · secondary · tertiary. The Lexicon tab in your Summary sheet has the WSET descriptors.' },
  { key: 'noseNotes', title: 'Nose Comments', kind: 'para' },
  { page: 'Structure and Palate', help: 'Structure first, then flavor intensity, finish and the flavors themselves.' },
  { key: 'sweetness', title: 'Sweetness', kind: 'mc', list: L.sweetness },
  { key: 'acidity', title: 'Acidity', kind: 'mc', list: L.five },
  { key: 'tannin', title: 'Tannin', kind: 'mc', list: L.five, help: 'Leave blank for most whites.' },
  { key: 'tanNature', title: 'Tannin Nature', kind: 'text', help: 'e.g. ripe, soft, fine-grained, grippy, green, coarse, chalky' },
  { key: 'alcohol', title: 'Alcohol', kind: 'mc', list: L.alcohol },
  { key: 'body', title: 'Body', kind: 'mc', list: L.body },
  { key: 'flavInt', title: 'Flavor Intensity', kind: 'mc', list: L.intensity },
  { key: 'finish', title: 'Finish', kind: 'mc', list: L.finish },
  { key: 'flavors', title: 'Flavors', kind: 'para', help: 'Same as the nose? Paste your aromas here and add what the palate shows.' },
  { key: 'palate', title: 'Palate Notes', kind: 'para', help: 'e.g. texture (oily, creamy, austere), pétillance, residual sugar' },
  { page: 'Quality and Aging', help: 'Your assessment, and why — balance, length, intensity, complexity.' },
  { key: 'quality', title: 'Quality', kind: 'mc', list: L.quality },
  { key: 'blic', title: 'Why (BLIC)', kind: 'check', list: L.blic },
  { key: 'qReason', title: 'Quality Reasoning', kind: 'para' },
  { key: 'aging', title: 'Bottle Aging', kind: 'mc', list: L.aging },
  { key: 'aReason', title: 'Aging Reasoning', kind: 'para' },
  { page: 'My Guess', help: 'Commit before the reveal.' },
  { key: 'open', title: 'Tasted Open', kind: 'check', list: ['Tasted Open, Not Blind'], help: 'Tick if you knew the wine — no guess, no score.' },
  { key: 'gGrape', title: 'Grape(s) — My Guess', kind: 'text' },
  { key: 'gCountry', title: 'Country — My Guess', kind: 'text', help: 'Write countries the same way every time (e.g. USA) so the score matches.' },
  { key: 'gRegion', title: 'Region — My Guess', kind: 'text' },
  { key: 'gVintage', title: 'Vintage — My Guess', kind: 'vintage' },
  { page: 'Reveal — Actual', help: 'Fill in after the reveal — now, or later with the edit link on your Summary.' },
  { key: 'producer', title: 'Producer / Wine Name', kind: 'text' },
  { key: 'aGrape', title: 'Grape(s) — Actual', kind: 'text' },
  { key: 'aCountry', title: 'Country — Actual', kind: 'text' },
  { key: 'aRegion', title: 'Region — Actual', kind: 'text' },
  { key: 'aVintage', title: 'Vintage — Actual', kind: 'vintage' },
];
const QS = Q.filter(q => q.key);
const EDIT_COL = 'Edit Link';

// ---------------------------------------------------------------- sheet names / layout
const SH = { HOW: 'How To Use', SUM: 'Summary', LOG: 'Tasting Log', LEX: 'Lexicon', TPL: '_Block', PRINT: '_Print' };
const COLW = [34, 92, 82, 20, 14, 100, 84, 14, 84, 180, 14, 84, 160, 14, 58, 98, 98];   // 17 columns, px
const NC = COLW.length;
const H = { PAD_T: 8, TXT: 24, BAR: 7, PAD_B: 12 };
const NSLOT = 7, BLOCK = 2 + 2 * NSLOT;          // 16 rows per wine
const FIRST = 5;                                 // first block row on the Summary
const CAPACITY = 300;                            // pre-sized wine slots (menu can add more)
const CTRL = { FIELD: 'C2', VALUE: 'F2', SORT: 'J2', ORDER: 'M2', STATUS: 'J1' };
const PER_PAGE = 3;

// ---------------------------------------------------------------- filter / sort definitions
const SCALES = {
  clarity: L.clarity, appInt: L.appInt, type: L.type, color: L.colorAll, condition: L.condition,
  noseInt: L.intensity, development: L.development, sweetness: L.sweetness, acidity: L.five,
  tannin: L.five, alcohol: L.alcohol, body: L.body, flavInt: L.intensity, finish: L.finish,
  quality: L.quality, aging: L.aging,
};
const FILTERS = [
  ['(no filter)', null], ['Date', 'dateLabel'], ['Wine type', 'type'], ['Color', 'color'],
  ['Grape (actual)', 'aGrape'], ['Grape (my guess)', 'gGrape'], ['Grape (either)', ['gGrape', 'aGrape']],
  ['Country (actual)', 'aCountry'], ['Country (my guess)', 'gCountry'], ['Country (either)', ['gCountry', 'aCountry']],
  ['Region (actual)', 'aRegion'], ['Region (my guess)', 'gRegion'], ['Region (either)', ['gRegion', 'aRegion']],
  ['Producer / Wine', 'producer'], ['Vintage (actual)', 'aVintage'],
  ['Clarity', 'clarity'], ['Appearance intensity', 'appInt'], ['Nose condition', 'condition'],
  ['Nose intensity', 'noseInt'], ['Development', 'development'], ['Sweetness', 'sweetness'],
  ['Acidity', 'acidity'], ['Tannin', 'tannin'], ['Alcohol', 'alcohol'], ['Body', 'body'],
  ['Flavor intensity', 'flavInt'], ['Finish', 'finish'], ['Quality', 'quality'], ['Bottle aging', 'aging'],
  ['Score', 'scoreLabel'], ['Blind or open', 'mode'],
];
const SORTS = [
  ['Date & Wine #', 'dateKey'], ['Color', 'color'], ['Grape (my guess)', 'gGrape'], ['Grape (actual)', 'aGrape'],
  ['Country (my guess)', 'gCountry'], ['Country (actual)', 'aCountry'], ['Region (my guess)', 'gRegion'],
  ['Region (actual)', 'aRegion'], ['Producer / Wine', 'producer'], ['Vintage (actual)', 'aVintage'],
  ['Clarity', 'clarity'], ['Appearance intensity', 'appInt'], ['Nose condition', 'condition'],
  ['Nose intensity', 'noseInt'], ['Development', 'development'], ['Sweetness', 'sweetness'], ['Acidity', 'acidity'],
  ['Tannin', 'tannin'], ['Alcohol', 'alcohol'], ['Body', 'body'], ['Flavor intensity', 'flavInt'],
  ['Finish', 'finish'], ['Quality', 'quality'], ['Bottle aging', 'aging'], ['Score', 'score'],
];

// ---------------------------------------------------------------- October 2026 wines (carried over from Excel)
const SEED = [
  { date: '2026-10-05', wineNo: 1, appInt: 'Pale', type: 'White', colorWhite: 'Lemon', appNotes: 'Watery meniscus, med+ viscosity',
    noseInt: 'Pronounced', development: 'Developing', aromas: 'Pineapple, honeydew melon, yellow apple, butterscotch, cream, brown butter, toast',
    sweetness: 'Dry', acidity: 'Medium(+)', alcohol: 'High', body: 'Medium(+)', flavInt: 'Medium(+)', flavors: 'Nose + butter.',
    palate: 'Fruit fades quickly, oak notes linger', finish: 'Medium', quality: 'Good', blic: 'Balance, Complexity',
    qReason: 'Medium finish mostly driven by oak. Balance and Length not up to Very Good or Outstanding levels as a consequence.',
    aging: 'Suitable', aReason: 'Alcohol and acidity would allow more aging.', gGrape: 'Chardonnay', gCountry: 'USA', gRegion: 'Napa Valley',
    gVintage: '2019', producer: 'Talley', aGrape: 'Chardonnay', aCountry: 'USA', aRegion: 'Arroyo Grande', aVintage: '2022' },
  { date: '2026-10-05', wineNo: 2, appInt: 'Deep', type: 'Red', colorRed: 'Ruby', appNotes: 'Staining in tears, high viscosity',
    noseInt: 'Pronounced', development: 'Developing', aromas: 'Cooked plums, blackberry, fig, prune, licorice, mint, soy sauce, cedar, smoke',
    sweetness: 'Dry', acidity: 'Medium(+)', tannin: 'Medium(+)', alcohol: 'Medium', body: 'Full', flavInt: 'Pronounced',
    flavors: 'Nose + bright black cherry, raspberry cobbler', palate: 'Possibly some RS. Wine still reads as "Dry" but with a slight kiss of sugar',
    finish: 'Long', quality: 'Very Good', blic: 'Balance, Length, Intensity, Complexity',
    qReason: 'Very complex, easy to drink. Primary and Tertiary fruit and oak dominate the nose and palate, not too many herbal, floral or earth notes to be found.',
    aging: 'Suitable', aReason: 'Alcohol, high acidity and remaining fruit concentration support further aging.',
    gGrape: 'Merlot', gCountry: 'France', gRegion: 'Right bank Bordeaux', gVintage: '2019', producer: 'Belle Glos Clark and Telephone',
    aGrape: 'Pinot Noir', aCountry: 'USA', aRegion: 'Sonoma, CA', aVintage: '2020' },
  { date: '2026-10-05', wineNo: 3, appInt: 'Medium', type: 'Red', colorRed: 'Ruby', appNotes: 'Watery meniscus, rim variation fading to garnet',
    noseInt: 'Medium(+)', development: 'Youthful', aromas: 'Blackberry, black cherry, black plum, black pepper, smoke, sage, medicinal, vanilla.',
    sweetness: 'Dry', acidity: 'Medium', tannin: 'Medium', tanNature: 'Grippy and green', alcohol: 'High', body: 'Medium(+)', flavInt: 'Medium(+)',
    flavors: 'Confirm aromas. Finish driven by peppery and bramble notes.', finish: 'Medium(+)', quality: 'Good', blic: 'Length, Intensity',
    qReason: 'Alcohol is very high and out of balance.', aging: 'Suitable', aReason: 'Structure and fruit presence support aging.',
    gGrape: 'Syrah', gCountry: 'Australia', gRegion: 'Barossa Valley, Australia', gVintage: '2023', producer: 'Juggernaut',
    aGrape: 'Pinot Noir', aCountry: 'USA', aRegion: 'Russian River Valley', aVintage: '2023' },
  { date: '2026-10-20', wineNo: 1, appInt: 'Pale', type: 'White', colorWhite: 'Lemon', noseInt: 'Medium(-)', development: 'Youthful',
    aromas: 'Lemon, grass, white flowers, wet stones, biscuit, pastry crust', sweetness: 'Dry', acidity: 'Medium(+)', alcohol: 'Medium',
    body: 'Medium(-)', flavInt: 'Medium', flavors: 'Same as nose. Slight phenolic bitterness.', finish: 'Medium', quality: 'Good',
    blic: 'Balance, Complexity', qReason: 'The wine is in balance. The aromas and flavors do not carry the complexity of a Very Good or Outstanding wine.',
    aging: 'Not Suitable', aReason: 'The wine lacks the structure to support extended aging. It is ready to drink and will not improve with age.',
    gGrape: 'Sauvignon Blanc', gCountry: 'USA', gRegion: 'Napa, California', gVintage: '2024', producer: 'Jean Max Roger',
    aGrape: 'Sauvignon Blanc', aCountry: 'France', aRegion: 'Menetou-Salon, FR', aVintage: '2023' },
];

// =================================================================== PURE LOGIC (no Google services)
function titleCase(s) {
  return String(s).replace(/(^|[\s\-\/(])([a-zà-ÿ])/g, (m, a, b) => a + b.toUpperCase()).replace(/E\.G\./g, 'e.g.');
}
/** Sentence case for notes: a capital at the start of each sentence. If the note was typed in Title Case,
 *  the other capitalized words are lowered; acronyms (RS, MLF) and words like "McLaren" are left alone. */
function sentenceCase(v) {
  let s = clean(v); if (!s) return '';
  s = String(s);
  const words = s.match(/[A-Za-zÀ-ÿ][A-Za-zÀ-ÿ'’\-]*/g) || [];
  const caps = words.filter(w => /^[A-ZÀ-Þ][a-zß-ÿ'’\-]*$/.test(w)).length;
  if (words.length > 2 && caps / words.length >= 0.6) {
    s = s.replace(/[A-Za-zÀ-ÿ][A-Za-zÀ-ÿ'’\-]*/g, w => (/^[A-ZÀ-Þ][a-zß-ÿ'’\-]*$/.test(w) ? w.toLowerCase() : w));
  }
  return s.replace(/(^|[.!?]\s+)([a-zà-ÿ])/g, (m, a, b) => a + b.toUpperCase());
}
function clean(v) {
  if (v === null || v === undefined) return '';
  if (v instanceof Date) return v;
  return String(v).replace(/\s+/g, ' ').trim().replace(/,$/, '').trim();
}
function canon(v, list) {                       // match a scale value regardless of capitals
  const s = clean(v); if (!s) return '';
  const hit = list.find(x => x.toLowerCase() === s.toLowerCase());
  return hit || titleCase(s);
}
function norm(s) { return clean(s).toString().toLowerCase(); }
function pad2(n) { return (n < 10 ? '0' : '') + n; }
function dateLabel(d) {
  if (!(d instanceof Date) || isNaN(d)) return '';
  return (d.getMonth() + 1) + '/' + d.getDate() + '/' + String(d.getFullYear()).slice(-2);
}

/** rows: array of objects keyed by Q keys (+ editLink, ts). Returns normalized wine records. */
function normalize(rows) {
  const out = [];
  const seen = {};
  rows.forEach((r, i) => {
    const d = r.date instanceof Date ? r.date : (r.date ? new Date(r.date) : null);
    const no = r.wineNo === '' || r.wineNo === null || r.wineNo === undefined ? '' : Number(r.wineNo);
    const has = Object.keys(r).some(k => k !== 'ts' && clean(r[k]) !== '');
    if (!has) return;
    const type = canon(r.type, L.type) || (clean(r.colorWhite) ? 'White' : clean(r.colorRose) ? 'Rosé' : clean(r.colorRed) ? 'Red' : '');
    const color = canon(clean(r.colorWhite) || clean(r.colorRose) || clean(r.colorRed) || clean(r.color), L.colorAll);
    const w = {
      row: i, date: d, wineNo: no, dateLabel: dateLabel(d),
      label: (dateLabel(d) ? dateLabel(d) + ', ' : '') + 'Wine #' + (no === '' ? '?' : no),
      dateKey: (d && !isNaN(d) ? d.getTime() / 86400000 : 0) * 1000 + (Number(no) || 0),
      type, color,
      clarity: canon(r.clarity, L.clarity), appInt: canon(r.appInt, L.appInt), appNotes: sentenceCase(r.appNotes),
      condition: canon(r.condition, L.condition), noseInt: canon(r.noseInt, L.intensity),
      development: canon(r.development, L.development), aromas: sentenceCase(r.aromas), noseNotes: sentenceCase(r.noseNotes),
      sweetness: canon(r.sweetness, L.sweetness), acidity: canon(r.acidity, L.five), tannin: canon(r.tannin, L.five),
      tanNature: sentenceCase(r.tanNature), alcohol: canon(r.alcohol, L.alcohol), body: canon(r.body, L.body),
      flavInt: canon(r.flavInt, L.intensity), finish: canon(r.finish, L.finish), flavors: sentenceCase(r.flavors),
      palate: sentenceCase(r.palate), quality: canon(r.quality, L.quality), blic: clean(r.blic), qReason: clean(r.qReason),
      aging: canon(r.aging, L.aging), aReason: clean(r.aReason),
      gGrape: clean(r.gGrape), gCountry: clean(r.gCountry), gRegion: clean(r.gRegion), gVintage: clean(r.gVintage),
      producer: clean(r.producer), aGrape: clean(r.aGrape), aCountry: clean(r.aCountry), aRegion: clean(r.aRegion),
      aVintage: clean(r.aVintage), editLink: clean(r.editLink),
    };
    const pairs = [['gGrape', 'aGrape'], ['gCountry', 'aCountry'], ['gRegion', 'aRegion'], ['gVintage', 'aVintage']];
    w.open = clean(r.open) !== '';
    w.mode = w.open ? 'Open' : 'Blind';
    if (w.open) { w.gGrape = w.gCountry = w.gRegion = w.gVintage = ''; }
    w.hits = pairs.map(([g, a]) => (w.open || w[a] === '') ? null : norm(w[g]) === norm(w[a]));
    const scored = w.hits.filter(h => h !== null);
    w.score = scored.length ? scored.filter(Boolean).length : '';
    w.scoreLabel = w.open ? 'Tasted open' : scored.length ? w.score + ' of ' + pairs.length : '';
    // a re-submitted Date + Wine # replaces the earlier entry
    const key = w.dateLabel + '#' + w.wineNo;
    if (w.dateLabel && w.wineNo !== '' && seen[key] !== undefined) out[seen[key]] = w;
    else { seen[key] = out.length; out.push(w); }
  });
  return out;
}

function fieldValues(w, field) {
  const keys = Array.isArray(field) ? field : [field];
  return keys.map(k => (w[k] === undefined || w[k] === null ? '' : String(w[k]))).filter(v => v !== '');
}
function filterOptions(wines, fieldLabel) {
  const def = FILTERS.find(f => f[0] === fieldLabel);
  if (!def || !def[1]) return ['(all)'];
  const field = def[1];
  const vals = {};
  wines.forEach(w => fieldValues(w, field).forEach(v => { vals[v.toLowerCase()] = vals[v.toLowerCase()] || v; }));
  let list = Object.keys(vals).map(k => vals[k]);
  const scale = !Array.isArray(field) && SCALES[field];
  if (scale) list.sort((a, b) => idx(scale, a) - idx(scale, b));
  else if (field === 'dateLabel') list.sort((a, b) => new Date(a) - new Date(b));
  else if (field === 'scoreLabel') list.sort((a, b) => parseFloat(b) - parseFloat(a));
  else list.sort((a, b) => a.localeCompare(b));
  return ['(all)'].concat(list);
}
function idx(list, v) { const i = list.findIndex(x => x.toLowerCase() === String(v).toLowerCase()); return i < 0 ? 99 : i; }

function applyFilterSort(wines, fieldLabel, value, sortLabel, order) {
  const def = FILTERS.find(f => f[0] === fieldLabel);
  let list = wines.slice();
  const val = clean(value);
  if (def && def[1] && val && val !== '(all)') {
    const field = def[1];
    const exact = !Array.isArray(field) && (SCALES[field] || field === 'dateLabel' || field === 'scoreLabel' || field === 'type' || field === 'mode');
    list = list.filter(w => fieldValues(w, field).some(v =>
      exact ? v.toLowerCase() === val.toLowerCase() : v.toLowerCase().indexOf(val.toLowerCase()) >= 0));
  }
  const sdef = SORTS.find(s => s[0] === sortLabel) || SORTS[0];
  const key = sdef[1];
  const scale = SCALES[key];
  const val2 = w => {
    if (key === 'color') return w.color ? idx(L.type, w.type) * 100 + idx(L.colorAll, w.color) : null;
    if (scale) return w[key] ? idx(scale, w[key]) : null;
    if (key === 'dateKey' || key === 'score') return w[key] === '' || w[key] === null ? null : Number(w[key]);
    return w[key] ? String(w[key]).toLowerCase() : null;
  };
  const dir = order === 'Descending' ? -1 : 1;
  list.sort((a, b) => {
    const va = val2(a), vb = val2(b);
    if (va === null && vb === null) return a.dateKey - b.dateKey;
    if (va === null) return 1;                     // blanks always last
    if (vb === null) return -1;
    if (va < vb) return -dir;
    if (va > vb) return dir;
    return a.dateKey - b.dateKey;
  });
  return list;
}

/** Values + backgrounds for one wine block (BLOCK x NC). Columns are 0-based here. */
function blockCells(w) {
  const V = [], B = [];
  for (let r = 0; r < BLOCK; r++) { V.push(new Array(NC).fill('')); B.push(new Array(NC).fill(C.PAPER)); }
  const T = k => 1 + 2 * k, Bar = k => 2 + 2 * k;
  V[0][0] = w.label;
  // appearance & nose (label B, value C, chip D)
  [['Clarity', 'clarity'], ['Intensity', 'appInt'], ['Color', 'color'], ['Condition', 'condition'],
   ['Nose Intensity', 'noseInt'], ['Development', 'development']].forEach(([lab, k], i) => {
    V[T(i)][1] = lab; V[T(i)][2] = w[k] || '';
    if (k === 'color' && SWATCH[w.color]) B[T(i)][3] = SWATCH[w.color];
  });
  // structure dashboard (label F, descriptor G, bar F:G on the bar row)
  [['Sweetness', 'sweetness', L.sweetness], ['Acidity', 'acidity', L.five], ['Tannin', 'tannin', L.five],
   ['Alcohol', 'alcohol', L.alcohol], ['Body', 'body', L.body], ['Flavor Intensity', 'flavInt', L.intensity],
   ['Finish', 'finish', L.finish]].forEach(([lab, k, list], i) => {
    V[T(i)][5] = lab; V[T(i)][6] = w[k] || '';
    if (w[k]) {
      const f = (idx(list, w[k]) + 1) / list.length;
      V[Bar(i)][5] = '=SPARKLINE({' + f.toFixed(3) + ',' + (1 - f).toFixed(3) +
        '},{"charttype","bar";"color1","' + C.SIG + '";"color2","' + C.LINE + '"})';
    }
  });
  // aromas & flavors (label I, text J) — label only when there is text
  [['Appearance', 'appNotes', 1], ['Aromas', 'aromas', 3], ['Nose Notes', 'noseNotes', 5], ['Flavors', 'flavors', 7], ['Tannin', 'tanNature', 11],
   ['Palate', 'palate', 12]].forEach(([lab, k, r]) => { if (w[k]) { V[r][8] = lab; V[r][9] = w[k]; } });
  // quality & aging (label L, value M)
  V[1][11] = 'Quality'; V[1][12] = w.quality || '';
  V[9][11] = 'Bottle Aging'; V[9][12] = w.aging || '';
  [['Why', 'blic', 3], ['Reasoning', 'qReason', 5], ['Aging', 'aReason', 11]].forEach(([lab, k, r]) => {
    if (w[k]) { V[r][11] = lab; V[r][12] = w[k]; }
  });
  // guess → actual (label O, guess P, actual Q)
  [['Grape', 'gGrape', 'aGrape'], ['Country', 'gCountry', 'aCountry'], ['Region', 'gRegion', 'aRegion'],
   ['Vintage', 'gVintage', 'aVintage']].forEach(([lab, g, a], i) => {
    V[T(i)][14] = lab; V[T(i)][15] = w[g]; V[T(i)][16] = w[a];
    if (w.hits[i] !== null && w[g] !== '') B[T(i)][15] = w.hits[i] ? C.GREEN : C.PINK;
  });
  V[T(4)][14] = w.open ? 'Tasting' : 'Score'; V[T(4)][15] = w.scoreLabel;
  V[T(5)][14] = 'Wine'; V[T(5)][15] = w.producer;
  if (w.editLink) V[T(6)][15] = '=HYPERLINK("' + w.editLink + '","Edit this wine  ↗")';
  return { V, B };
}

// =================================================================== SETUP
function setup() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const existing = PropertiesService.getDocumentProperties().getProperty('formId');
  if (existing && ss.getSheetByName(SH.LOG)) {                  // never rebuild the Form or touch the Tasting Log twice
    // Already set up: only the Summary, Lexicon and How To Use tabs are rebuilt. The Form and Tasting Log are never touched.
    rebuildViews();
    notify('Summary, Lexicon and How To Use tabs rebuilt. Your Form and every wine in the Tasting Log were kept.');
    return;
  }
  ss.setSpreadsheetTimeZone(Session.getScriptTimeZone());
  const sum = getOrMake(ss, SH.SUM), how = getOrMake(ss, SH.HOW), lex = getOrMake(ss, SH.LEX), tpl = getOrMake(ss, SH.TPL);
  ss.getSheets().forEach(s => { if (s.getName() === 'Sheet1' && ss.getSheets().length > 1) ss.deleteSheet(s); });

  // ---- the Form
  const form = buildForm(ss, sum);
  // ---- its response sheet becomes the Tasting Log
  const log = linkLog(ss, form);
  seedLog(log);
  // ---- Summary, template, lexicon, how-to
  buildTemplate(tpl);
  buildSummaryFrame(sum, form);
  buildLexicon(lex);
  buildHowTo(how, form, ss, sum);
  ss.setActiveSheet(sum); ss.moveActiveSheet(1);
  ss.setActiveSheet(how); ss.moveActiveSheet(2);
  tpl.hideSheet();
  // ---- triggers
  ScriptApp.getProjectTriggers().forEach(t => ScriptApp.deleteTrigger(t));
  ScriptApp.newTrigger('handleSubmit').forSpreadsheet(ss).onFormSubmit().create();
  ScriptApp.newTrigger('handleEdit').forSpreadsheet(ss).onEdit().create();
  PropertiesService.getDocumentProperties().setProperties({ formId: form.getId(), rendered: '0' });
  PropertiesService.getScriptProperties().setProperty('ssId', ss.getId());
  refreshEditLinks();
  renderSummary();
  ss.setActiveSheet(sum);
  notify('Blind Tasting Notes is ready.\n\nForm link (bookmark it on your phone):\n' +
    form.getPublishedUrl() + '\n\nIt is also on the "How To Use" tab.');
}

/** A pop-up when the Sheet is open in front of you; otherwise a line in the Apps Script execution log. */
function notify(msg) {
  try { SpreadsheetApp.getUi().alert(msg); }
  catch (err) { console.log(msg); }
}

function rebuildViews() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const form = FormApp.openById(PropertiesService.getDocumentProperties().getProperty('formId'));
  const sum = getOrMake(ss, SH.SUM), how = getOrMake(ss, SH.HOW), lex = getOrMake(ss, SH.LEX), tpl = getOrMake(ss, SH.TPL);
  PropertiesService.getScriptProperties().setProperty('ssId', ss.getId());
  buildTemplate(tpl); tpl.hideSheet();
  buildSummaryFrame(sum, form);
  buildLexicon(lex);
  buildHowTo(how, form, ss, sum);
  PropertiesService.getDocumentProperties().setProperty('rendered', '0');
  renderSummary();
  ss.setActiveSheet(sum);
}

function getOrMake(ss, name) { return ss.getSheetByName(name) || ss.insertSheet(name); }

function buildForm(ss, sum) {
  const summaryUrl = ss.getUrl() + '#gid=' + sum.getSheetId();
  const form = FormApp.create('Blind Tasting Notes');
  form.setDescription('WSET Level 4 · Systematic Approach to Tasting Wine\n\n' +
    'One wine per submission. Work down the grid — appearance, nose, structure and palate, quality — ' +
    'then commit your guess before the reveal.\n\nView, filter and sort every wine on your Summary:\n' + summaryUrl);
  form.setProgressBar(true).setAllowResponseEdits(true).setShowLinkToRespondAgain(true)
      .setConfirmationMessage('Saved.  Your Summary updates in a few seconds:\n' + summaryUrl);
  const pages = {}, pending = [];
  Q.forEach(q => {
    if (q.page) {
      const p = form.addPageBreakItem().setTitle(q.page);
      if (q.help) p.setHelpText(q.help);
      if (q.id) pages[q.id] = p;
      if (q.goTo) pending.push([p, q.goTo]);
      return;
    }
    let it;
    if (q.kind === 'date') it = form.addDateItem();
    else if (q.kind === 'int') it = form.addTextItem().setValidation(
      FormApp.createTextValidation().setHelpText('A whole number, e.g. 1').requireWholeNumber().build());
    else if (q.kind === 'vintage') it = form.addTextItem().setValidation(
      FormApp.createTextValidation().setHelpText('A 4-digit year, or NV').requireTextMatchesPattern('^([12][0-9]{3}|[Nn][Vv])$').build());
    else if (q.kind === 'text') it = form.addTextItem();
    else if (q.kind === 'para') it = form.addParagraphTextItem();
    else if (q.kind === 'check') it = form.addCheckboxItem().setChoiceValues(q.list);
    else if (q.kind === 'mc' || q.kind === 'branch') it = form.addMultipleChoiceItem();
    it.setTitle(q.title);
    if (q.help) it.setHelpText(q.help);
    if (q.req) it.setRequired(true);
    if (q.kind === 'mc') it.setChoiceValues(q.list);
    if (q.kind === 'branch') pending.push([it, null]);
  });
  pending.forEach(([item, goTo]) => {
    if (goTo) item.setGoToPage(pages[goTo]);
    else item.setChoices([item.createChoice('White', pages.pWhite), item.createChoice('Rosé', pages.pRose),
                          item.createChoice('Red', pages.pRed)]);
  });
  return form;
}

function linkLog(ss, form) {
  form.setDestination(FormApp.DestinationType.SPREADSHEET, ss.getId());
  SpreadsheetApp.flush();
  let log = null;
  for (let tries = 0; tries < 10 && !log; tries++) {
    Utilities.sleep(1500);
    const fresh = SpreadsheetApp.openById(ss.getId());
    log = fresh.getSheets().find(s => s.getFormUrl && s.getFormUrl());
  }
  if (!log) throw new Error('The Form response sheet did not appear. Reload the Sheet and run setup again.');
  const old = ss.getSheetByName(SH.LOG);
  if (old && old.getSheetId() !== log.getSheetId()) ss.deleteSheet(old);
  log.setName(SH.LOG);
  const hdr = log.getRange(1, 1, 1, log.getLastColumn()).getValues()[0];
  if (hdr.indexOf(EDIT_COL) < 0) log.getRange(1, hdr.length + 1).setValue(EDIT_COL);
  const last = log.getLastColumn();
  log.getRange(1, 1, 1, last).setFontFamily(C.SANS).setFontWeight('bold').setFontColor(C.SIG)
     .setBackground('#E6D5DA').setWrap(true).setVerticalAlignment('middle');
  log.setFrozenRows(1); log.setFrozenColumns(3);
  log.setRowHeight(1, 40);
  log.getRange('A:A').setNumberFormat('m/d/yy h:mm');
  const dateCol = hdr.indexOf('Tasting Date') + 1;
  if (dateCol > 0) log.getRange(2, dateCol, log.getMaxRows() - 1).setNumberFormat('m/d/yy');
  log.setTabColor(C.GOLD);
  return log;
}

function seedLog(log) {
  if (log.getLastRow() > 1) return;                 // never overwrite real entries
  const hdr = log.getRange(1, 1, 1, log.getLastColumn()).getValues()[0];
  const rows = SEED.map(s => hdr.map(h => {
    if (h === 'Timestamp') return new Date(s.date + 'T20:00:00');
    const q = QS.find(x => x.title === h);
    if (!q) return '';
    if (q.key === 'date') return new Date(s.date + 'T12:00:00');
    return s[q.key] === undefined ? '' : s[q.key];
  }));
  log.getRange(2, 1, rows.length, hdr.length).setValues(rows);
}

// ---- one formatted wine block on the hidden template sheet
function buildTemplate(tpl) {
  tpl.clear(); tpl.getRange(1, 1, tpl.getMaxRows(), tpl.getMaxColumns()).breakApart();
  ensureSize(tpl, BLOCK + 2, NC);
  COLW.forEach((w, i) => tpl.setColumnWidth(i + 1, w));
  setBlockHeights(tpl, 1);
  const R = (r, c, nr, nc) => tpl.getRange(1 + r, c, nr || 1, nc || 1);
  const all = R(0, 1, BLOCK, NC);
  all.setBackground(C.PAPER).setFontFamily(C.SANS).setFontSize(8).setFontColor(C.INK)
     .setVerticalAlignment('middle').setWrapStrategy(SpreadsheetApp.WrapStrategy.CLIP);
  const label = rng => rng.setFontFamily(C.SERIF).setFontStyle('italic').setFontWeight('bold').setFontColor(C.INK).setFontSize(8);
  const value = rng => rng.setFontFamily(C.SANS).setFontWeight('bold').setFontColor(C.GOLD).setHorizontalAlignment('right');
  const prose = rng => rng.setFontFamily(C.SANS).setFontColor(C.GOLD).setFontSize(8).setVerticalAlignment('top')
                          .setWrapStrategy(SpreadsheetApp.WrapStrategy.WRAP).setHorizontalAlignment('left');
  // wine label (rotated)
  R(0, 1, BLOCK, 1).merge().setTextRotation(90).setFontFamily(C.SERIF).setFontStyle('italic').setFontWeight('bold')
     .setFontSize(10).setFontColor(C.SIG).setHorizontalAlignment('center').setVerticalAlignment('middle');
  for (let k = 0; k < NSLOT; k++) {
    const t = 1 + 2 * k;
    if (k < 6) {                                   // appearance & nose pairs
      label(R(t, 2, 2, 1).merge());
      if (k === 2) { value(R(t, 3, 2, 1).merge()); R(t, 4, 2, 1).merge(); }
      else value(R(t, 3, 2, 2).merge());
    }
    label(R(t, 6)).setVerticalAlignment('bottom');                    // dashboard
    value(R(t, 7)).setVerticalAlignment('bottom');
    R(t + 1, 6, 1, 2).merge();
  }
  // aromas & flavors
  [[1, 2], [3, 2], [5, 2], [7, 4], [11, 1], [12, 3]].forEach(([r, n]) => {
    label(R(r, 9, n, 1).merge()).setVerticalAlignment('top');
    prose(R(r, 10, n, 1).merge());
  });
  // quality & aging
  [[1, 2, false], [3, 2, true], [5, 4, true], [9, 2, false], [11, 4, true]].forEach(([r, n, isProse]) => {
    label(R(r, 12, n, 1).merge()).setVerticalAlignment(isProse ? 'top' : 'middle');
    const v = R(r, 13, n, 1).merge();
    if (isProse) prose(v); else value(v);
  });
  // guess → actual
  for (let k = 0; k < 4; k++) {
    const t = 1 + 2 * k;
    label(R(t, 15, 2, 1).merge());
    R(t, 16, 2, 1).merge().setFontWeight('bold').setFontColor(C.INK).setHorizontalAlignment('center')
      .setWrapStrategy(SpreadsheetApp.WrapStrategy.WRAP).setFontSize(8);
    R(t, 17, 2, 1).merge().setFontWeight('bold').setFontStyle('italic').setFontColor(C.SIG)
      .setHorizontalAlignment('center').setWrapStrategy(SpreadsheetApp.WrapStrategy.WRAP).setFontSize(8);
  }
  label(R(9, 15, 2, 1).merge());
  R(9, 16, 2, 2).merge().setFontWeight('bold').setFontSize(10).setFontColor(C.GOLD).setHorizontalAlignment('center');
  label(R(11, 15, 2, 1).merge());
  R(11, 16, 2, 2).merge().setFontFamily(C.SERIF).setFontStyle('italic').setFontWeight('bold').setFontColor(C.SIG)
     .setHorizontalAlignment('center').setWrapStrategy(SpreadsheetApp.WrapStrategy.WRAP);
  R(13, 16, 2, 2).merge().setFontSize(7).setFontColor(C.MUTED).setHorizontalAlignment('center');
  // rules: hairline gutters, a warm rule under every wine
  [5, 8, 11, 14].forEach(c => R(1, c, BLOCK - 2, 1)
    .setBorder(null, true, null, null, null, null, C.LINE, SpreadsheetApp.BorderStyle.SOLID));
  R(BLOCK - 1, 1, 1, NC).setBorder(null, null, true, null, null, null, C.RULE, SpreadsheetApp.BorderStyle.SOLID_MEDIUM);
}

/** Row heights (px) for one wine block, grown so wrapped text is never cut off. */
const FIT = { CW: 5.4, CW_BOLD: 5.9, LINE: 14, PAD: 8 };    // Archivo 8 pt, measured + safety margin
function textLines(text, widthPx, cw) {
  const usable = Math.max(20, widthPx - FIT.PAD);
  let lines = 0;
  String(text || '').split(/\n/).forEach(par => {
    let cur = 0; lines++;
    par.split(/\s+/).filter(Boolean).forEach(word => {
      const w = word.length * cw, sp = cur ? cw : 0;
      if (cur && cur + sp + w > usable) { lines++; cur = 0; }
      if (w > usable) { lines += Math.ceil(w / usable) - 1; cur = w % usable; } else cur += (cur ? cw : 0) + w;
    });
  });
  return lines;
}
function blockHeights(w) {
  const h = [H.PAD_T];
  for (let k = 0; k < NSLOT; k++) h.push(H.TXT, H.BAR);
  h.push(H.PAD_B);
  const need = (r0, r1, text, width, cw) => {
    if (!text) return;
    const px = textLines(text, width, cw) * FIT.LINE + 6;
    let have = 0; for (let r = r0; r <= r1; r++) have += h[r];
    if (px <= have) return;
    const txtRows = []; for (let r = r0; r <= r1; r++) if (r % 2 === 1) txtRows.push(r);
    const add = Math.ceil((px - have) / txtRows.length);
    txtRows.forEach(r => { h[r] += add; });
  };
  const J = COLW[9], M = COLW[12], P = COLW[15], PQ = COLW[15] + COLW[16];
  need(1, 2, w.appNotes, J, FIT.CW); need(3, 4, w.aromas, J, FIT.CW); need(5, 6, w.noseNotes, J, FIT.CW); need(7, 10, w.flavors, J, FIT.CW);
  need(11, 11, w.tanNature, J, FIT.CW); need(12, 14, w.palate, J, FIT.CW);
  need(3, 4, w.blic, M, FIT.CW); need(5, 8, w.qReason, M, FIT.CW); need(11, 14, w.aReason, M, FIT.CW);
  [['gGrape', 'aGrape', 1], ['gCountry', 'aCountry', 3], ['gRegion', 'aRegion', 5], ['gVintage', 'aVintage', 7]].forEach(([g, a, r]) => {
    const t = textLines(w[g], P, FIT.CW_BOLD) >= textLines(w[a], P, FIT.CW_BOLD) ? w[g] : w[a];
    need(r, r + 1, t, P, FIT.CW_BOLD);
  });
  need(11, 12, w.producer, PQ, FIT.CW_BOLD);
  return h;
}
function baseHeight(r) { return r === 0 ? H.PAD_T : r === BLOCK - 1 ? H.PAD_B : r % 2 === 1 ? H.TXT : H.BAR; }

/** Set only the rows that differ from the standard block; reset rows grown last time. Returns grown rows. */
function applyBlockHeights(sheet, first, wines, prevTall) {
  const want = {};
  wines.forEach((w, i) => blockHeights(w).forEach((px, r) => { if (px !== baseHeight(r)) want[first + i * BLOCK + r] = px; }));
  (prevTall || []).forEach(row => { if (!(row in want)) sheet.setRowHeight(row, baseHeight((row - first) % BLOCK)); });
  Object.keys(want).forEach(row => sheet.setRowHeight(Number(row), want[row]));
  return Object.keys(want).map(Number);
}

function setBlockHeights(sheet, top) {
  sheet.setRowHeight(top, H.PAD_T);
  for (let k = 0; k < NSLOT; k++) { sheet.setRowHeight(top + 1 + 2 * k, H.TXT); sheet.setRowHeight(top + 2 + 2 * k, H.BAR); }
  sheet.setRowHeight(top + BLOCK - 1, H.PAD_B);
}

function ensureSize(sheet, rows, cols) {
  if (sheet.getMaxRows() < rows) sheet.insertRowsAfter(sheet.getMaxRows(), rows - sheet.getMaxRows());
  if (sheet.getMaxColumns() < cols) sheet.insertColumnsAfter(sheet.getMaxColumns(), cols - sheet.getMaxColumns());
  if (sheet.getMaxColumns() > cols) sheet.deleteColumns(cols + 1, sheet.getMaxColumns() - cols);
}

function writeHeader(sheet, top) {                      // section headers (2 rows) used on Summary and print pages
  const S = [[1, 1, '#'], [2, 4, 'APPEARANCE & NOSE'], [6, 7, 'STRUCTURE'], [9, 10, 'AROMAS & FLAVORS'],
             [12, 13, 'QUALITY & AGING'], [15, 17, 'GUESS  →  ACTUAL']];
  sheet.getRange(top, 1, 2, NC).setBackground(C.PAPER);
  S.forEach(([a, b, t]) => {
    const r = sheet.getRange(top, a, 1, b - a + 1);
    if (b > a) r.merge();
    r.setValue(t).setFontFamily(C.SANS).setFontWeight('bold').setFontSize(8).setFontColor(C.SIG)
     .setVerticalAlignment('bottom').setHorizontalAlignment(t === '#' ? 'center' : 'left')
     .setBorder(null, null, true, null, null, null, C.SIG, SpreadsheetApp.BorderStyle.SOLID_MEDIUM);
  });
  [[16, 'My Guess'], [17, 'Actual']].forEach(([c, t]) => sheet.getRange(top + 1, c).setValue(t)
    .setFontFamily(C.SERIF).setFontStyle('italic').setFontWeight('bold').setFontSize(8).setFontColor(C.INK)
    .setHorizontalAlignment('center'));
  sheet.setRowHeight(top, 22); sheet.setRowHeight(top + 1, 18);
}

function buildSummaryFrame(sum, form) {
  sum.clear(); sum.getRange(1, 1, sum.getMaxRows(), sum.getMaxColumns()).breakApart();
  ensureSize(sum, FIRST + CAPACITY * BLOCK, NC);
  sum.setHiddenGridlines(true);
  sum.setTabColor(C.SIG);
  COLW.forEach((w, i) => sum.setColumnWidth(i + 1, w));
  sum.getRange(1, 1, 4, NC).setBackground(C.PAPER).setFontFamily(C.SANS).setVerticalAlignment('middle');
  // row 1: title, status, add-a-wine
  sum.getRange('A1:G1').merge().setValue('Blind Tasting Notes').setFontFamily(C.SERIF).setFontStyle('italic')
     .setFontWeight('bold').setFontSize(16).setFontColor(C.SIG);
  sum.getRange('H1:I1').merge().setValue('WSET L4 SAT').setFontFamily(C.SERIF).setFontStyle('italic')
     .setFontSize(8).setFontColor(C.MUTED).setHorizontalAlignment('left');
  sum.getRange(CTRL.STATUS + ':M1').merge().setFontSize(8).setFontStyle('italic').setFontColor(C.MUTED);
  sum.getRange('O1:Q1').merge().setFormula('=HYPERLINK("' + form.getPublishedUrl() + '","＋  ADD A WINE")')
     .setBackground(C.SIG).setFontColor(C.WHITE).setFontWeight('bold').setFontSize(9).setHorizontalAlignment('center');
  sum.setRowHeight(1, 34);
  // row 2: filter + sort controls
  const lab = (a1, t) => sum.getRange(a1).setValue(t).setFontSize(8).setFontWeight('bold').setFontColor(C.SIG)
    .setHorizontalAlignment('right');
  lab('B2', 'FILTER'); lab('I2', 'SORT BY'); lab('L2', 'ORDER');
  const box = (a1, v, list) => sum.getRange(a1).merge().setNumberFormat('@').setValue(v).setBackground(C.WHITE).setFontColor(C.GOLD)
    .setFontWeight('bold').setFontSize(9).setHorizontalAlignment('center')
    .setBorder(true, true, true, true, null, null, C.GOLD, SpreadsheetApp.BorderStyle.SOLID)
    .setDataValidation(SpreadsheetApp.newDataValidation().requireValueInList(list, true).setAllowInvalid(false).build());
  box('C2:D2', '(no filter)', FILTERS.map(f => f[0]));
  box('F2:G2', '(all)', ['(all)']);
  box('J2', 'Date & Wine #', SORTS.map(s => s[0]));
  box('M2', 'Ascending', ['Ascending', 'Descending']);
  sum.getRange('F2:G2').setDataValidation(SpreadsheetApp.newDataValidation().requireValueInList(['(all)'], true)
     .setAllowInvalid(true).build());
  sum.getRange('E2').setValue('is').setFontColor(C.MUTED).setHorizontalAlignment('center');
  sum.setRowHeight(2, 26);
  writeHeader(sum, 3);
  sum.setFrozenRows(4);
  // pre-size the wine slots (one-time cost)
  sum.setRowHeights(FIRST, CAPACITY * BLOCK, H.TXT);
  for (let i = 0; i < CAPACITY; i++) {
    const top = FIRST + i * BLOCK;
    sum.setRowHeight(top, H.PAD_T);
    for (let k = 0; k < NSLOT; k++) sum.setRowHeight(top + 2 + 2 * k, H.BAR);
    sum.setRowHeight(top + BLOCK - 1, H.PAD_B);
  }
  PropertiesService.getDocumentProperties().setProperties({ capacity: String(CAPACITY), tall: '' });
}

// =================================================================== RENDER
function readWines() {
  const ss = getSS();
  const log = ss.getSheetByName(SH.LOG);
  if (!log || log.getLastRow() < 2) return [];
  const data = log.getRange(1, 1, log.getLastRow(), log.getLastColumn()).getValues();
  const hdr = data[0];
  const map = {};
  hdr.forEach((h, i) => {
    const q = QS.find(x => x.title === h);
    if (q) map[i] = q.key; else if (h === EDIT_COL) map[i] = 'editLink'; else if (h === 'Timestamp') map[i] = 'ts';
  });
  const rows = data.slice(1).map(r => { const o = {}; r.forEach((v, i) => { if (map[i]) o[map[i]] = v; }); return o; });
  const wines = normalize(rows);
  const app = appUrl();
  const tz = ss.getSpreadsheetTimeZone();
  wines.forEach(w => {
    w.ymd = w.date instanceof Date && !isNaN(w.date) ? Utilities.formatDate(w.date, tz, 'yyyy-MM-dd') : '';
    if (app && w.ymd && w.wineNo !== '') w.editLink = app + '?d=' + w.ymd + '&n=' + w.wineNo;   // edit in the Entry app
  });
  return wines;
}

function renderSummary() {
  const lock = LockService.getDocumentLock();
  if (!lock.tryLock(30000)) return;
  try {
    const ss = getSS();
    const sum = ss.getSheetByName(SH.SUM), tpl = ss.getSheetByName(SH.TPL);
    const props = PropertiesService.getDocumentProperties();
    const all = readWines();
    const field = sum.getRange(CTRL.FIELD).getDisplayValue(), value = sum.getRange(CTRL.VALUE).getDisplayValue();
    const sortBy = sum.getRange(CTRL.SORT).getDisplayValue(), order = sum.getRange(CTRL.ORDER).getDisplayValue();
    let wines = applyFilterSort(all, field, value, sortBy, order);
    let cap = Number(props.getProperty('capacity') || CAPACITY);
    if (wines.length > cap) { extendCapacity(Math.ceil((wines.length - cap) / 50) * 50); cap = Number(props.getProperty('capacity')); }
    // clear what was drawn last time
    const prev = Number(props.getProperty('rendered') || 0);
    if (prev > 0) sum.getRange(FIRST, 1, prev * BLOCK, NC).breakApart().clear();
    sum.getRange(CTRL.STATUS).setValue('Showing ' + wines.length + ' of ' + all.length + ' wine' + (all.length === 1 ? '' : 's') +
      (field && field !== '(no filter)' && value && value !== '(all)' ? '  ·  ' + field + ': ' + value : ''));
    if (!wines.length) {
      const prevTall = (props.getProperty('tall') || '').split(',').filter(Boolean).map(x => parseInt(x, 36));
      applyBlockHeights(sum, FIRST, [], prevTall);
      props.setProperty('tall', ''); props.setProperty('rendered', '0'); return;
    }
    drawBlocks(sum, tpl, FIRST, wines);
    props.setProperty('rendered', String(wines.length));
    const prevTall = (props.getProperty('tall') || '').split(',').filter(Boolean).map(x => parseInt(x, 36));
    const tall = applyBlockHeights(sum, FIRST, wines, prevTall);
    const packed = tall.map(x => x.toString(36)).join(',');
    props.setProperty('tall', packed.length < 8500 ? packed : '');
    const app = appUrl();
    if (app) sum.getRange('O1').setFormula('=HYPERLINK("' + app + '","＋  ADD A WINE")');
  } finally { lock.releaseLock(); }
}

function drawBlocks(sheet, tpl, first, wines) {
  // formats + merges: copy the template once, then double the copied run until it covers every wine
  tpl.getRange(1, 1, BLOCK, NC).copyTo(sheet.getRange(first, 1));
  let have = 1;
  while (have < wines.length) {
    const k = Math.min(have, wines.length - have);
    sheet.getRange(first, 1, k * BLOCK, NC).copyTo(sheet.getRange(first + have * BLOCK, 1));
    have += k;
  }
  const V = [], Bg = [];
  wines.forEach(w => { const b = blockCells(w); b.V.forEach(r => V.push(r)); b.B.forEach(r => Bg.push(r)); });
  const rng = sheet.getRange(first, 1, V.length, NC);
  rng.setValues(V);
  rng.setBackgrounds(Bg);
}

function extendCapacity(n) {
  const ss = getSS(), sum = ss.getSheetByName(SH.SUM);
  const props = PropertiesService.getDocumentProperties();
  const cap = Number(props.getProperty('capacity') || CAPACITY);
  n = n || 100;
  const start = FIRST + cap * BLOCK;
  ensureSize(sum, start + n * BLOCK, NC);
  sum.setRowHeights(start, n * BLOCK, H.TXT);
  for (let i = 0; i < n; i++) {
    const top = start + i * BLOCK;
    sum.setRowHeight(top, H.PAD_T);
    for (let k = 0; k < NSLOT; k++) sum.setRowHeight(top + 2 + 2 * k, H.BAR);
    sum.setRowHeight(top + BLOCK - 1, H.PAD_B);
  }
  props.setProperty('capacity', String(cap + n));
}

// =================================================================== TRIGGERS + MENU
function handleEdit(e) {
  if (!e || !e.range) return;
  const sh = e.range.getSheet();
  if (sh.getName() === SH.LOG) { renderSummary(); return; }  // hand edits to the log show up too
  if (sh.getName() !== SH.SUM || e.range.getRow() !== 2) return;
  const a1 = e.range.getA1Notation();
  if (a1 === 'C2' || a1 === 'C2:D2') {                    // new filter field → new value list
    const field = sh.getRange(CTRL.FIELD).getDisplayValue();
    const opts = filterOptions(readWines(), field);
    sh.getRange('F2:G2').setDataValidation(SpreadsheetApp.newDataValidation()
      .requireValueInList(opts.slice(0, 500), true).setAllowInvalid(true).build());
    sh.getRange(CTRL.VALUE).setValue('(all)');
  }
  renderSummary();
}

function handleSubmit(e) {
  refreshEditLinks();
  refreshFilterList();
  renderSummary();
}

function refreshFilterList() {
  const sum = getSS().getSheetByName(SH.SUM);
  const field = sum.getRange(CTRL.FIELD).getDisplayValue();
  sum.getRange('F2:G2').setDataValidation(SpreadsheetApp.newDataValidation()
    .requireValueInList(filterOptions(readWines(), field).slice(0, 500), true).setAllowInvalid(true).build());
}

function refreshEditLinks() {
  const ss = getSS(), log = ss.getSheetByName(SH.LOG);
  const id = PropertiesService.getDocumentProperties().getProperty('formId');
  if (!log || !id || log.getLastRow() < 2) return;
  const form = FormApp.openById(id);
  const byTime = {};
  form.getResponses().forEach(r => { byTime[Math.floor(r.getTimestamp().getTime() / 1000)] = r.getEditResponseUrl(); });
  const hdr = log.getRange(1, 1, 1, log.getLastColumn()).getValues()[0];
  const ec = hdr.indexOf(EDIT_COL) + 1;
  if (ec < 1) return;
  const ts = log.getRange(2, 1, log.getLastRow() - 1, 1).getValues();
  const cur = log.getRange(2, ec, ts.length, 1).getValues();
  const out = ts.map((t, i) => {
    const url = t[0] instanceof Date ? byTime[Math.floor(t[0].getTime() / 1000)] : null;
    return [url || cur[i][0]];
  });
  log.getRange(2, ec, out.length, 1).setValues(out);
}

function onOpen() {
  SpreadsheetApp.getUi().createMenu('Blind Tasting')
    .addItem('Rebuild Summary layout', 'setup')
    .addItem('Refresh Summary', 'renderSummary')
    .addItem('Export Summary PDF (Letter, landscape)', 'exportSummaryPdf')
    .addItem('Show app links (Entry, Summary, Form)', 'showFormLink')
    .addSeparator()
    .addItem('Add 100 wine slots', 'extendCapacity')
    .addToUi();
}

function showFormLink() {
  const id = PropertiesService.getDocumentProperties().getProperty('formId');
  const url = FormApp.openById(id).getPublishedUrl();
  const app = appUrl();
  const html = HtmlService.createHtmlOutput('<div style="font:14px Georgia;padding:8px">' +
    (app ? '<p><b><a href="' + app + '" target="_blank">Open the Entry app</a></b><br><span style="font-size:12px;color:#6E6068">' +
      app + '</span></p><p><b><a href="' + app + '?view=summary" target="_blank">Open the web Summary</a></b><br>' +
      '<span style="font-size:12px;color:#6E6068">' + app + '?view=summary</span></p>' :
      '<p style="color:#6E6068">Entry app not deployed yet — see the How To Use tab.</p>') +
    '<p><a href="' + url + '" target="_blank">Open the Form (backup)</a><br><span style="font-size:12px;color:#6E6068">' + url +
    '</span></p></div>').setWidth(520).setHeight(260);
  SpreadsheetApp.getUi().showModalDialog(html, 'Blind Tasting links');
}

// =================================================================== PDF EXPORT (3 wines per page)
function exportSummaryPdf() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sum = ss.getSheetByName(SH.SUM), tpl = ss.getSheetByName(SH.TPL);
  const all = readWines();
  const wines = applyFilterSort(all, sum.getRange(CTRL.FIELD).getDisplayValue(), sum.getRange(CTRL.VALUE).getDisplayValue(),
                                sum.getRange(CTRL.SORT).getDisplayValue(), sum.getRange(CTRL.ORDER).getDisplayValue());
  if (!wines.length) { SpreadsheetApp.getUi().alert('No wines to export.'); return; }
  let pr = ss.getSheetByName(SH.PRINT);
  if (pr) ss.deleteSheet(pr);
  pr = ss.insertSheet(SH.PRINT);
  pr.setHiddenGridlines(true);
  COLW.forEach((w, i) => pr.setColumnWidth(i + 1, w));
  // page geometry: fit-to-width scale, then pad each page so it holds exactly 3 wines
  const totalW = COLW.reduce((a, b) => a + b, 0);
  const scale = Math.min(1, (11 - 0.6) * 96 / totalW);
  const pagePx = (8.5 - 0.8) * 96 / scale - 40;            // 40px safety
  const avail = pagePx - (30 + 22 + 18);
  const sized = wines.map(w => ({ w, px: blockHeights(w).reduce((a, b) => a + b, 0) }));
  const pagesList = [];
  sized.forEach(x => {
    const cur = pagesList[pagesList.length - 1];
    if (cur && cur.items.length < PER_PAGE && cur.px + x.px <= avail) { cur.items.push(x.w); cur.px += x.px; }
    else pagesList.push({ items: [x.w], px: x.px });
  });
  ensureSize(pr, pagesList.length * (3 + PER_PAGE * BLOCK + 1) + 2, NC);
  let row = 1;
  pagesList.forEach((pg, p) => {
    pr.getRange(row, 1, 1, NC).merge().setValue('Blind Tasting Notes').setFontFamily(C.SERIF).setFontStyle('italic')
      .setFontWeight('bold').setFontSize(13).setFontColor(C.SIG).setHorizontalAlignment('center').setBackground(C.PAPER);
    pr.setRowHeight(row, 30);
    writeHeader(pr, row + 1);
    const first = row + 3;
    pg.items.forEach((w, i) => setBlockHeights(pr, first + i * BLOCK));
    drawBlocks(pr, tpl, first, pg.items);
    applyBlockHeights(pr, first, pg.items, []);
    row = first + pg.items.length * BLOCK;
    if (p < pagesList.length - 1) {
      pr.setRowHeight(row, Math.max(2, Math.floor(avail - pg.px)));
      row += 1;
    }
  });
  SpreadsheetApp.flush();
  const url = 'https://docs.google.com/spreadsheets/d/' + ss.getId() + '/export?format=pdf&gid=' + pr.getSheetId() +
    '&size=letter&portrait=false&fitw=true&gridlines=false&printtitle=false&sheetnames=false&pagenum=UNDEFINED' +
    '&fzr=false&top_margin=0.4&bottom_margin=0.4&left_margin=0.3&right_margin=0.3&horizontal_alignment=CENTER' +
    '&vertical_alignment=TOP&r1=0&c1=0&r2=' + (row) + '&c2=' + NC;
  const blob = UrlFetchApp.fetch(url, { headers: { Authorization: 'Bearer ' + ScriptApp.getOAuthToken() } }).getBlob()
    .setName('Blind Tasting Notes ' + Utilities.formatDate(new Date(), ss.getSpreadsheetTimeZone(), 'yyyy-MM-dd') + '.pdf');
  const file = DriveApp.createFile(blob);
  ss.deleteSheet(pr);
  const html = HtmlService.createHtmlOutput('<div style="font:14px Georgia;padding:8px"><p>Your Summary PDF is ready (' +
    wines.length + ' wine' + (wines.length === 1 ? '' : 's') + ').</p><p><a href="' + file.getUrl() +
    '" target="_blank">Open the PDF in Google Drive</a></p></div>').setWidth(420).setHeight(130);
  SpreadsheetApp.getUi().showModalDialog(html, 'Export complete');
}

// =================================================================== LEXICON + HOW TO
function buildLexicon(lex) {
  lex.clear();
  const rows = [
    ['Primary Aromas and Flavors', 'The aromas and flavors of the grape and alcoholic fermentation'],
    ['Floral', 'Blossom, Elderflower, Honeysuckle, Jasmine, Rose, Violet'],
    ['Green Fruit', 'Apple, Pear, Gooseberry, Grape'], ['Citrus Fruit', 'Grapefruit, Lemon, Lime, Orange'],
    ['Stone Fruit', 'Peach, Apricot, Nectarine'], ['Tropical Fruit', 'Banana, Lychee, Mango, Melon, Passion Fruit, Pineapple'],
    ['Red Fruit', 'Redcurrant, Cranberry, Raspberry, Strawberry, Red Cherry, Red Plum'],
    ['Black Fruit', 'Blackcurrant, Blackberry, Blueberry, Black Cherry, Black Plum'],
    ['Herbaceous', 'Green Bell Pepper (Capsicum), Grass, Tomato Leaf, Asparagus'],
    ['Herbal', 'Eucalyptus, Mint, Fennel, Dill, Dried Herbs (e.g. Thyme, Oregano)'],
    ['Spice', 'Black/White Pepper, Licorice, Cinnamon'], ['Fruit Ripeness', 'Unripe Fruit, Ripe Fruit, Dried Fruit, Cooked Fruit'],
    ['Other', 'e.g. Simple, Wet Stones, Candy'],
    ['Secondary Aromas and Flavors', 'The aromas and flavors of post-fermentation winemaking'],
    ['Yeast (Lees, Autolysis, Flor)', 'Biscuit/Graham Cracker, Bread, Toasted Bread, Pastry, Brioche, Bread Dough, Cheese, Yogurt, Acetaldehyde'],
    ['Malolactic Conversion', 'Butter, Cheese, Cream'],
    ['Oak', 'Vanilla, Cloves, Coconut, Cedar, Charred Wood, Smoke, Chocolate, Coffee'],
    ['Tertiary Aromas and Flavors', 'The aromas and flavors of maturation'],
    ['Red Wine', 'Dried Fruit (e.g. Prune, Raisin, Fig), Cooked Fruit (e.g. Cooked Plum, Cooked Cherry), Leather, Earth, Mushroom, Meat, Tobacco, Wet Leaves, Forest Floor, Caramel'],
    ['White Wine', 'Dried Fruit (e.g. Dried Apricot, Raisin), Orange Marmalade, Petrol (Gasoline), Cinnamon, Ginger, Nutmeg, Almond, Hazelnut, Honey, Caramel'],
    ['Deliberately Oxidized Wines', 'Almond, Hazelnut, Walnut, Chocolate, Coffee, Caramel'],
  ];
  lex.setHiddenGridlines(true);
  lex.getRange('A1').setValue('Wine-Lexicon').setFontFamily(C.SERIF).setFontStyle('italic').setFontWeight('bold')
     .setFontSize(16).setFontColor(C.SIG);
  lex.getRange('A2').setValue('Supporting the WSET Level 4 Systematic Approach to Tasting Wine').setFontFamily(C.SERIF)
     .setFontStyle('italic').setFontSize(9).setFontColor(C.MUTED);
  lex.getRange(4, 1, rows.length, 2).setValues(rows).setFontFamily(C.SANS).setFontSize(10).setFontColor(C.INK)
     .setVerticalAlignment('top').setWrap(true);
  rows.forEach((r, i) => {
    const rr = lex.getRange(4 + i, 1, 1, 2);
    if (/Aromas and Flavors$/.test(r[0])) rr.setBackground('#E6D5DA').setFontColor(C.SIG).setFontWeight('bold')
      .setFontFamily(C.SERIF).setFontStyle('italic');
    else { lex.getRange(4 + i, 1).setFontWeight('bold');
      rr.setBorder(null, null, true, null, null, null, C.LINE, SpreadsheetApp.BorderStyle.SOLID); }
  });
  lex.setColumnWidth(1, 220); lex.setColumnWidth(2, 640);
  lex.getRange(1, 1, lex.getMaxRows(), 2).setBackground(C.PAPER);
}

function buildHowTo(how, form, ss, sum) {
  how.clear(); how.setHiddenGridlines(true);
  how.setColumnWidth(1, 24); how.setColumnWidth(2, 720);
  how.getRange(1, 1, 40, 2).setBackground(C.PAPER);
  how.getRange('B2').setValue('Blind Tasting Notes — How To Use').setFontFamily(C.SERIF).setFontStyle('italic')
     .setFontWeight('bold').setFontSize(18).setFontColor(C.SIG);
  how.getRange('B3').setFormula('=HYPERLINK("' + form.getPublishedUrl() + '","＋  Open the Form to add a wine")')
     .setFontFamily(C.SANS).setFontWeight('bold').setFontSize(11).setFontColor(C.SIG);
  how.getRange('B4').setValue('Bookmark the Form on your phone or iPad home screen (Share › Add to Home Screen).')
     .setFontFamily(C.SANS).setFontStyle('italic').setFontSize(9).setFontColor(C.MUTED);
  const tips = [
    ['Add a wine', 'Open the Entry app (the ＋ ADD A WINE button on the Summary, or the icon on your home screen). Set the date and wine number, tap through the four sections, then Save. Tap a selected choice again to clear it. Unsaved changes are kept on that device if the page closes.'],
    ['Edit a wine', 'Every wine on the Summary has an "Edit this wine" link that opens it in the Entry app. In the app you can also pick any saved wine from "Open a saved wine". Saving the same date and wine number updates that wine.'],
    ['Backup: the Form', 'The Google Form still works and lands in the same log. Blind Tasting menu › Show Entry app + Form links.'],
    ['Web Summary', 'The Summary tab in the Entry app shows every wine as an elegant card on a phone and as a five-column grid on an iPad in landscape or a computer. Filter and sort update instantly; Print makes a clean three-wines-a-page PDF from any device. Tap the pencil on a wine to edit it.'],
    ['Sheet Summary (backup)', 'One block per wine, labeled like 10/5/26, Wine #1: appearance and nose, the structure dashboard, your aromas and flavors, quality and aging, and your guess beside the actual answer with a score out of 4. Correct guesses show green, misses pink.'],
    ['Filter and sort', 'At the top of the Summary: pick a FILTER field (e.g. Grape (actual)), then a value from the second drop-down (e.g. Pinot Noir). SORT BY and ORDER arrange what is showing. The Summary redraws itself after each change — give it a few seconds.'],
    ['Print or email', 'From a computer: Blind Tasting menu › Export Summary PDF. It exports whatever the Summary is showing, three wines per US Letter landscape page, and saves the PDF to your Google Drive.'],
    ['Tasting Log', 'Every Form submission is one row here. Leave its column headers as they are — the Summary reads them.'],
    ['Lexicon', 'The WSET Level 4 Wine-Lexicon descriptors for aromas and flavors.'],
  ];
  let r = 6;
  tips.forEach(([h, t]) => {
    how.getRange(r, 2).setValue(h).setFontFamily(C.SERIF).setFontStyle('italic').setFontWeight('bold').setFontSize(12).setFontColor(C.SIG);
    how.getRange(r + 1, 2).setValue(t).setFontFamily(C.SANS).setFontSize(10).setFontColor(C.INK).setWrap(true)
       .setVerticalAlignment('top');
    how.setRowHeight(r + 1, 44);
    r += 3;
  });
  how.getRange(r, 2).setValue('Adapted from the WSET Level 4 SAT and Wine-Lexicon (Issue 1.2, 2023) © Wine & Spirit Education Trust. For personal study use.')
     .setFontFamily(C.SANS).setFontStyle('italic').setFontSize(8).setFontColor(C.MUTED);
  how.setTabColor(C.GOLD);
}

// =================================================================== ENTRY APP (web app: phone, iPad, computer)
// Deploy once: Deploy › New deployment › Web app · Execute as: Me · Who has access: Only myself.
function getSS() {
  const a = SpreadsheetApp.getActiveSpreadsheet();
  if (a) return a;
  return SpreadsheetApp.openById(PropertiesService.getScriptProperties().getProperty('ssId'));
}
const APP_VERSION = 'v2.8';
function appUrl() { return PropertiesService.getScriptProperties().getProperty('appUrl') || ''; }

function doGet(e) {
  try {
    const url = ScriptApp.getService().getUrl();
    if (url && /\/exec$/.test(url) && url !== appUrl()) PropertiesService.getScriptProperties().setProperty('appUrl', url);
  } catch (err) { /* not deployed as a web app */ }
  const p = (e && e.parameter) || {};
  let self = '';
  try { self = ScriptApp.getService().getUrl() || ''; } catch (err) {}
  const boot = JSON.stringify({ d: /^\d{4}-\d{2}-\d{2}$/.test(p.d || '') ? p.d : '', n: Number(p.n) || 0, self: self,
    view: p.view === 'summary' ? 'summary' : 'entry' }).replace(/</g, '\\u003c');
  const html = APP_HTML.split('__LOGIC__').join(appLogic()).split('__BOOT__').join(boot).split('__VER__').join(APP_VERSION);
  const out = HtmlService.createHtmlOutput(html).setTitle('Blind Tasting Notes');
  try { out.addMetaTag('viewport', 'width=device-width, initial-scale=1'); } catch (err) { /* page still opens */ }
  return out;
}

/** The same filter / sort code the Sheet Summary uses, shipped to the web page so both always agree. */
function appLogic() {
  return ['var L = ' + JSON.stringify(L) + ';', 'var SCALES = ' + JSON.stringify(SCALES) + ';',
    'var FILTERS = ' + JSON.stringify(FILTERS) + ';', 'var SORTS = ' + JSON.stringify(SORTS) + ';',
    titleCase, clean, canon, norm, idx, fieldValues, filterOptions, applyFilterSort]
    .map(x => (typeof x === 'function' ? x.toString() : x)).join('\n').replace(/<\/script/gi, '<\\/script');
}

/** Every wine, normalized exactly as the Sheet Summary sees it (Dates removed for the browser). */
function appAll() {
  return readWines().map(w => { const o = Object.assign({}, w); delete o.date; delete o.editLink; return o; });
}

function appPing() { return true; }

function appSummaryUrl() {
  const ss = getSS(), sum = ss.getSheetByName(SH.SUM);
  return ss.getUrl() + (sum ? '#gid=' + sum.getSheetId() : '');
}

function appWineList(wines) {
  const list = wines.filter(w => w.ymd && w.wineNo !== '')
    .map(w => ({ d: w.ymd, n: Number(w.wineNo), label: w.label, producer: w.producer }));
  list.sort((a, b) => (a.d < b.d ? 1 : a.d > b.d ? -1 : b.n - a.n));     // newest first
  const pick = keys => {
    const seen = {};
    wines.forEach(w => keys.forEach(k => { const v = String(w[k] || '').trim(); if (v && !seen[v.toLowerCase()]) seen[v.toLowerCase()] = v; }));
    return Object.keys(seen).map(k => seen[k]).sort((a, b) => a.localeCompare(b));
  };
  return { wines: list, lists: { grape: pick(['gGrape', 'aGrape']), country: pick(['gCountry', 'aCountry']), region: pick(['gRegion', 'aRegion']) } };
}

function appInit() {
  const ss = getSS();
  return { scales: L, all: appAll(), urls: { sheet: appSummaryUrl() },
           today: Utilities.formatDate(new Date(), ss.getSpreadsheetTimeZone(), 'yyyy-MM-dd') };
}

// ---- Tasting Log access by Date + Wine #
function logTable() {
  const ss = getSS(), log = ss.getSheetByName(SH.LOG);
  const data = log.getRange(1, 1, Math.max(1, log.getLastRow()), log.getLastColumn()).getValues();
  const hdr = data[0];
  const tz = ss.getSpreadsheetTimeZone();
  const dc = hdr.indexOf('Tasting Date'), nc = hdr.indexOf('Wine #');
  const keyOf = r => (r[dc] instanceof Date ? Utilities.formatDate(r[dc], tz, 'yyyy-MM-dd') : '') + '#' + Number(r[nc]);
  return { log, data, hdr, tz, keyOf };
}
function findRow(t, d, n) {
  if (!d || !n) return -1;
  const want = d + '#' + Number(n);
  for (let i = t.data.length - 1; i >= 1; i--) if (t.keyOf(t.data[i]) === want) return i;   // latest wins
  return -1;
}

const APP_SCALE = { clarity: L.clarity, appInt: L.appInt, type: L.type, condition: L.condition, noseInt: L.intensity,
  development: L.development, sweetness: L.sweetness, acidity: L.five, tannin: L.five, alcohol: L.alcohol, body: L.body,
  flavInt: L.intensity, finish: L.finish, quality: L.quality, aging: L.aging };

function appLoad(d, n) {
  const t = logTable();
  const i = findRow(t, d, n);
  if (i < 0) return null;
  const row = t.data[i], rec = {};
  t.hdr.forEach((h, c) => {
    const q = QS.find(x => x.title === h);
    if (!q) return;
    let v = row[c];
    if (q.key === 'date') v = v instanceof Date ? Utilities.formatDate(v, t.tz, 'yyyy-MM-dd') : '';
    else if (q.key === 'wineNo') v = Number(v) || '';
    else if (v instanceof Date) v = Utilities.formatDate(v, t.tz, 'M/d/yy');
    else v = v === null || v === undefined ? '' : String(v);
    rec[q.key] = v;
  });
  rec.color = canon(rec.colorWhite || rec.colorRose || rec.colorRed || '', L.colorAll);
  delete rec.colorWhite; delete rec.colorRose; delete rec.colorRed;
  Object.keys(APP_SCALE).forEach(k => { rec[k] = canon(rec[k] || '', APP_SCALE[k]); });
  if (!rec.type && rec.color) rec.type = L.white.indexOf(rec.color) >= 0 ? 'White' : L.rose.indexOf(rec.color) >= 0 ? 'Rosé' : 'Red';
  return rec;
}

function ensureLogColumn(title) {
  const log = getSS().getSheetByName(SH.LOG);
  const hdr = log.getRange(1, 1, 1, log.getLastColumn()).getValues()[0];
  if (hdr.indexOf(title) < 0) {
    log.getRange(1, hdr.length + 1).setValue(title).setFontFamily(C.SANS).setFontWeight('bold').setFontColor(C.SIG)
       .setBackground('#E6D5DA').setWrap(true).setVerticalAlignment('middle');
  }
}

function appSave(rec, orig, force) {
  if (!rec || !/^\d{4}-\d{2}-\d{2}$/.test(rec.date || '') || !(Number(rec.wineNo) > 0)) throw new Error('Date and Wine # are required.');
  const lock = LockService.getDocumentLock();
  if (!lock.tryLock(20000)) throw new Error('The log is busy — try Save again in a moment.');
  let label;
  try {
    ensureLogColumn('Tasted Open');
    ensureLogColumn('Nose Comments');
    const t = logTable();
    const iOrig = orig ? findRow(t, orig.date, orig.wineNo) : -1;
    const iNew = findRow(t, rec.date, rec.wineNo);
    const p = rec.date.split('-');
    label = Number(p[1]) + '/' + Number(p[2]) + '/' + p[0].slice(2) + ', Wine #' + Number(rec.wineNo);
    if (iNew >= 0 && iNew !== iOrig && !force) {
      const prodCol = t.hdr.indexOf('Producer / Wine Name');
      const prod = prodCol >= 0 ? String(t.data[iNew][prodCol] || '') : '';
      return { conflict: label + ' is already in your log' + (prod ? ' (' + prod + ')' : '') + '.' };
    }
    const target = iOrig >= 0 ? iOrig : iNew;
    const base = target >= 0 ? t.data[target].slice() : new Array(t.hdr.length).fill('');
    const txt = v => { v = v === null || v === undefined ? '' : String(v).trim(); return /^[=+\-@]/.test(v) ? "'" + v : v; };
    const out = t.hdr.map((h, c) => {
      if (h === 'Timestamp') return new Date();
      const q = QS.find(x => x.title === h);
      if (!q) return base[c];                                   // Edit Link and any extra columns stay as they were
      switch (q.key) {
        case 'date': return new Date(Number(p[0]), Number(p[1]) - 1, Number(p[2]), 12);
        case 'wineNo': return Number(rec.wineNo);
        case 'colorWhite': return rec.type === 'White' ? txt(rec.color) : '';
        case 'colorRose': return rec.type === 'Rosé' ? txt(rec.color) : '';
        case 'colorRed': return rec.type === 'Red' ? txt(rec.color) : '';
        case 'gGrape': case 'gCountry': case 'gRegion': case 'gVintage': return rec.open ? '' : txt(rec[q.key]);
        default: return txt(rec[q.key]);
      }
    });
    const rowNo = target >= 0 ? target + 1 : t.log.getLastRow() + 1;
    t.log.getRange(rowNo, 1, 1, out.length).setValues([out]);
    if (iNew >= 0 && iOrig >= 0 && iNew !== iOrig) t.log.deleteRow(iNew + 1);   // renumbered onto an existing wine: replace it
    SpreadsheetApp.flush();
  } finally { lock.releaseLock(); }
  refreshFilterList();
  renderSummary();
  return { ok: true, label: label, all: appAll() };
}

// =================================================================== APP PAGE (Entry + Summary)
const APP_HTML = `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Archivo:wght@400;500;600;700&family=Playfair+Display:ital,wght@0,600;0,700;1,500;1,600;1,700&display=swap" rel="stylesheet">
<style>
/* ======================================================================  tokens */
:root{
  --sig:#6D1A36; --sig-hi:#86274A; --sig-lo:#4D0F25; --sig-tint:#F6ECEF;
  --gold:#9A7438; --gold-ink:#7E5C26; --gold-hi:#C9A35E; --gold-tint:#F6EFE2;
  --ink:#1F1A1D; --ink-2:#4A4146; --muted:#83777C; --faint:#B7ACA3;
  --paper:#F8F5EF; --card:#FFFFFF; --line:#ECE5DA; --line-2:#DED4C5; --seg:#F1EBE2;
  --ok:#E3EFDC; --ok-ink:#2F5A22; --ok-line:#C2DBB5; --no:#F7DDDD; --no-ink:#8A2430; --no-line:#EBBDBD;
  --serif:'Playfair Display',Georgia,'Times New Roman',serif;
  --sans:'Archivo',-apple-system,BlinkMacSystemFont,'Helvetica Neue',Arial,sans-serif;
  --r:18px; --r-sm:12px;
  --sh-1:0 1px 2px rgba(31,26,29,.04),0 2px 6px rgba(31,26,29,.04);
  --sh-2:0 1px 2px rgba(31,26,29,.05),0 10px 28px -8px rgba(31,26,29,.12);
  --ease:cubic-bezier(.2,.7,.2,1);
}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html{-webkit-text-size-adjust:100%}
html,body{margin:0;background:var(--paper);color:var(--ink);font-family:var(--sans);font-size:15px;line-height:1.4;
  -webkit-font-smoothing:antialiased;font-feature-settings:"tnum" 1,"lnum" 1}
button,input,select,textarea{font:inherit;color:inherit}
button{cursor:pointer}
.wrap{max-width:1240px;margin:0 auto;padding:0 16px}
.hidden{display:none !important}
.eyebrow{font:600 10px/1 var(--sans);letter-spacing:.2em;text-transform:uppercase}

/* ======================================================================  masthead */
.mast{position:relative;color:#fff;overflow:hidden;
  background:radial-gradient(120% 140% at 0% 0%,#8A2C4C 0%,rgba(138,44,76,0) 55%),
             linear-gradient(160deg,#741D3B 0%,#5A1229 70%,#4A0E22 100%);
  padding:calc(14px + env(safe-area-inset-top)) 0 0}
.mast:after{content:"";position:absolute;left:0;right:0;bottom:0;height:1px;background:linear-gradient(90deg,transparent,rgba(201,163,94,.65),transparent)}
.mast .wrap{display:flex;align-items:flex-end;gap:16px;padding-bottom:14px}
.mast .brand .eyebrow{color:var(--gold-hi)}
.mast .sm{display:none}
.mast h1{margin:6px 0 0;font:italic 700 24px/1.05 var(--serif);letter-spacing:.005em}
.mast .sp{flex:1}
.tabs{position:relative;display:grid;grid-template-columns:1fr 1fr;padding:3px;border-radius:999px;
  background:rgba(255,255,255,.10);box-shadow:inset 0 0 0 1px rgba(255,255,255,.16);min-width:200px}
.tabs .thumb{position:absolute;top:3px;bottom:3px;left:3px;width:calc(50% - 3px);border-radius:999px;background:#fff;
  box-shadow:0 2px 8px rgba(0,0,0,.18);transition:transform .32s var(--ease)}
.tabs[data-on="summary"] .thumb{transform:translateX(100%)}
.tabs button{position:relative;z-index:1;border:0;background:none;color:rgba(255,255,255,.86);font:600 13px/1 var(--sans);
  padding:10px 16px;letter-spacing:.02em;transition:color .25s}
.tabs button[aria-selected="true"]{color:var(--sig)}

/* ======================================================================  shared bits */
.card{background:var(--card);border-radius:var(--r);box-shadow:var(--sh-1);border:1px solid var(--line)}
.btn{height:50px;border-radius:14px;border:1px solid var(--line-2);background:#fff;font:600 15px/1 var(--sans);color:var(--ink);
  padding:0 18px;transition:transform .12s,box-shadow .2s,background .2s}
.btn:active{transform:scale(.98)}
.btn.pri{border:0;color:#fff;background:linear-gradient(180deg,var(--sig-hi),var(--sig) 55%,var(--sig-lo));
  box-shadow:inset 0 1px 0 rgba(255,255,255,.18),0 8px 20px -8px rgba(109,26,54,.6)}
.btn:disabled{opacity:.55}
.ghost{border:1px solid var(--line-2);background:#fff;border-radius:999px;font:600 12.5px/1 var(--sans);color:var(--ink-2);
  height:36px;padding:0 14px;display:inline-flex;align-items:center;gap:6px}
.ghost svg{width:15px;height:15px}
select,input[type=date],input[type=text],textarea{border:1px solid var(--line-2);border-radius:var(--r-sm);background:#FFFEFC;outline:none;
  transition:border-color .2s,box-shadow .2s}
select:focus,input:focus,textarea:focus{border-color:var(--gold);box-shadow:0 0 0 4px rgba(154,116,56,.14)}
select{appearance:none;-webkit-appearance:none;height:40px;padding:0 34px 0 12px;font-size:14px;
  background:#FFFEFC url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='8' viewBox='0 0 12 8'%3E%3Cpath d='M1 1.5l5 5 5-5' fill='none' stroke='%239A7438' stroke-width='1.6' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E") no-repeat right 13px center}
.toast{position:fixed;left:50%;bottom:calc(92px + env(safe-area-inset-bottom));transform:translate(-50%,16px);opacity:0;z-index:40;
  background:rgba(31,26,29,.92);color:#fff;padding:11px 18px;border-radius:999px;font-size:13.5px;transition:.3s var(--ease);
  pointer-events:none;max-width:92vw;text-align:center;box-shadow:0 10px 30px rgba(0,0,0,.2);backdrop-filter:blur(8px)}
.toast.show{opacity:1;transform:translate(-50%,0)}
.modal{position:fixed;inset:0;background:rgba(31,26,29,.42);backdrop-filter:blur(3px);display:none;align-items:center;justify-content:center;
  z-index:50;padding:22px}
.modal.show{display:flex}
.modal .box{background:#fff;border-radius:22px;max-width:420px;width:100%;padding:24px;box-shadow:0 30px 80px rgba(0,0,0,.25)}
.modal p{margin:0 0 18px;line-height:1.5;font-size:15px}
.modal .acts{display:flex;gap:10px}.modal .acts .btn{flex:1}
.loading{padding:56px 0;text-align:center;color:var(--muted);font:italic 500 16px/1.4 var(--serif)}
.foot{text-align:center;font-size:11px;color:var(--faint);padding:22px 0 8px;letter-spacing:.04em}
.foot a{color:var(--muted)}

/* ======================================================================  ENTRY */
.idbar{padding:16px 0 6px}
.idbar .grid{display:grid;grid-template-columns:minmax(150px,190px) auto 1fr;gap:12px;align-items:end}
.fld label{display:block;margin:0 0 7px 2px;color:var(--sig)}
input[type=date]{height:44px;padding:0 12px;width:100%;font-size:15px}
.stepper{display:flex;align-items:center;height:44px;border:1px solid var(--line-2);border-radius:var(--r-sm);background:#FFFEFC}
.stepper button{width:42px;height:42px;border:0;background:none;color:var(--sig);font-size:20px;line-height:1}
.stepper span{min-width:28px;text-align:center;font:700 16px/1 var(--sans)}
#load{height:44px;width:100%;color:var(--ink-2)}
.strip{position:sticky;top:0;z-index:20;background:rgba(248,245,239,.86);backdrop-filter:saturate(1.6) blur(14px);
  -webkit-backdrop-filter:saturate(1.6) blur(14px);border-bottom:1px solid rgba(222,212,197,.7)}
.strip .wrap{display:flex;align-items:center;gap:12px;height:52px}
.strip b{font:italic 700 20px/1 var(--serif);color:var(--sig);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pill{font:600 11px/1 var(--sans);padding:6px 10px;border-radius:999px;background:var(--seg);color:var(--muted);white-space:nowrap}
.pill.dirty{background:#F7EAD0;color:#7A5717}.pill.saved{background:var(--ok);color:var(--ok-ink)}
#entryMain{padding-top:6px}
.sec{background:var(--card);border:1px solid var(--line);border-radius:var(--r);box-shadow:var(--sh-1);margin:14px 0;overflow:hidden;
  transition:box-shadow .3s}
.sec.open{box-shadow:var(--sh-2)}
.sec>header{display:flex;align-items:center;gap:14px;padding:16px 18px;cursor:pointer;user-select:none}
.sec>header .n{font:600 11px/1 var(--sans);letter-spacing:.12em;color:var(--gold);width:22px;flex:none}
.sec>header .t{font:italic 700 19px/1.1 var(--serif);color:var(--sig);flex:none}
.sec>header .s{flex:1;min-width:0;font-size:12.5px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;text-align:right}
.sec>header .chev{flex:none;width:20px;height:20px;color:var(--faint);transition:transform .3s var(--ease)}
.sec.open>header .chev{transform:rotate(90deg);color:var(--sig)}
.sec .body{display:none;padding:2px 18px 18px}
.sec.open .body{display:block;animation:rise .35s var(--ease)}
@keyframes rise{from{opacity:0;transform:translateY(-4px)}to{opacity:1;transform:none}}
.sub{display:flex;align-items:center;gap:12px;margin:14px 0 2px;color:var(--gold)}
.sub:after{content:"";flex:1;height:1px;background:var(--line)}
.row{display:grid;grid-template-columns:132px 1fr;gap:10px;align-items:center;padding:9px 0}
.row+.row{border-top:1px solid #F3EEE6}
.lab{font:600 13.5px/1.25 var(--sans);color:var(--ink);letter-spacing:.005em}
/* pills */
.opts{display:flex;flex-wrap:wrap;gap:7px}
.opt{border:1px solid var(--line-2);background:#fff;border-radius:999px;padding:0 14px;min-height:38px;font:500 13.5px/1 var(--sans);
  color:var(--ink-2);display:inline-flex;align-items:center;gap:7px;transition:background .18s,color .18s,border-color .18s,box-shadow .18s}
.opt:hover{border-color:var(--faint)}
.opt.on{color:#fff;border-color:transparent;font-weight:600;
  background:linear-gradient(180deg,var(--sig-hi),var(--sig) 60%,var(--sig-lo));box-shadow:inset 0 1px 0 rgba(255,255,255,.2),0 4px 12px -4px rgba(109,26,54,.55)}
.opt .dot{width:12px;height:12px;border-radius:50%;box-shadow:inset 0 0 0 1px rgba(0,0,0,.14)}
.opt.on .dot{box-shadow:0 0 0 2px rgba(255,255,255,.85)}
/* segmented scales */
.seg{display:flex;background:var(--seg);border-radius:12px;padding:3px;gap:2px}
.seg .opt{flex:1 1 0;justify-content:center;border:0;border-radius:9px;min-height:36px;padding:0 4px;background:transparent;font-size:13px;min-width:0}
.seg .opt:hover{background:rgba(255,255,255,.6)}
.seg .opt.on{color:#fff;background:linear-gradient(180deg,var(--sig-hi),var(--sig) 60%,var(--sig-lo))}
.hint{font:500 12.5px/1.3 var(--sans);color:var(--muted)}
.note{display:block;padding:10px 0 4px}
.note .lab{display:flex;align-items:center;justify-content:space-between;margin-bottom:8px}
textarea,.note input[type=text],.row input[type=text]{width:100%;padding:11px 13px;font-size:15px;line-height:1.45;color:var(--ink)}
textarea{min-height:48px;resize:none;overflow:hidden;display:block}
.mini{border:1px solid rgba(154,116,56,.5);color:var(--gold-ink);background:var(--gold-tint);border-radius:999px;font:600 11.5px/1 var(--sans);
  padding:8px 12px}
.next{display:flex;justify-content:flex-end;margin-top:14px}
.next button{border:0;background:var(--sig-tint);color:var(--sig);font:600 13px/1 var(--sans);padding:11px 16px;border-radius:999px}
.gr{display:grid;grid-template-columns:78px 1fr 1fr;gap:8px 10px;align-items:center;margin-top:10px}
.gr .h{text-align:center;color:var(--muted)}.gr .h.a{color:var(--sig)}
.gr input{width:100%;padding:10px 12px;font-size:15px}
.gr input.hit{background:var(--ok);border-color:var(--ok-line)}
.gr input.miss{background:var(--no);border-color:var(--no-line)}
.openrow{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin:2px 0 10px}
.opt.tog .box{width:16px;height:16px;border-radius:5px;border:1.5px solid var(--faint);display:inline-grid;place-items:center;font-size:11px;line-height:1}
.opt.tog.on .box{border-color:rgba(255,255,255,.85);color:#fff}
.gr.open{grid-template-columns:78px 1fr}
.pw{padding-top:16px}
.scoreline .ns{font:500 13px/1 var(--sans);color:var(--muted)}
.openbadge{flex:none;height:30px;padding:0 12px;border-radius:999px;display:grid;place-items:center;background:var(--gold-tint);
  color:var(--gold-ink);font:600 10px/1 var(--sans);letter-spacing:.16em;text-transform:uppercase}
.gx.one{grid-template-columns:64px 1fr}
.gx.one .ga{border-radius:9px;border-left:0}
.idwho{display:none}
.scoreline{display:flex;justify-content:space-between;align-items:center;margin-top:16px;padding-top:14px;border-top:1px solid var(--line)}
.scoreline b{font:600 15px/1 var(--sans);color:var(--sig)}
.scoreline span{font:600 22px/1 var(--serif);color:var(--gold)}
.bar{position:fixed;left:0;right:0;bottom:0;z-index:30;background:rgba(248,245,239,.86);backdrop-filter:saturate(1.6) blur(16px);
  -webkit-backdrop-filter:saturate(1.6) blur(16px);border-top:1px solid rgba(222,212,197,.8);padding:10px 0 calc(10px + env(safe-area-inset-bottom))}
.bar .wrap{display:flex;gap:10px}
.bar .btn{flex:1}.bar .btn.pri{flex:2}
#entryView{padding-bottom:calc(86px + env(safe-area-inset-bottom))}
#entryMain{display:flex;flex-direction:column}
.col{display:contents}
.sec[data-i="0"]{order:0}.sec[data-i="1"]{order:1}.sec[data-i="2"]{order:2}.sec[data-i="3"]{order:3}

/* ======================================================================  SUMMARY */
.tools{position:sticky;top:0;z-index:20;background:rgba(248,245,239,.88);backdrop-filter:saturate(1.6) blur(14px);
  -webkit-backdrop-filter:saturate(1.6) blur(14px);border-bottom:1px solid rgba(222,212,197,.7)}
.tools .wrap{display:grid;grid-template-columns:1fr 1fr;gap:8px 10px;padding-top:12px;padding-bottom:12px}
.tools .f label{display:block;margin:0 0 6px 2px;color:var(--sig)}
.tools select{width:100%}
.tools .acts{grid-column:1 / -1;display:flex;gap:8px;align-items:center}
.tools .acts .sp{flex:1}
.ord svg{transition:transform .25s var(--ease)}.ord[data-desc="1"] svg{transform:rotate(180deg)}
.dens{display:inline-flex;background:var(--seg);border-radius:999px;padding:3px}
.dens button{border:0;background:none;height:30px;padding:0 12px;border-radius:999px;font:600 12px/1 var(--sans);color:var(--muted)}
.dens button.on{background:#fff;color:var(--sig);box-shadow:0 1px 4px rgba(0,0,0,.08)}
.showing{font:italic 500 14px/1.3 var(--serif);color:var(--muted);margin:18px 2px 2px}
.showing b{font-style:normal;font-family:var(--sans);font-weight:600;color:var(--ink-2)}
.wines{display:flex;flex-direction:column;gap:14px;margin:12px 0 0}
.wine{position:relative;background:var(--card);border:1px solid var(--line);border-radius:var(--r);box-shadow:var(--sh-2);overflow:hidden}
.wine:before{content:"";position:absolute;left:0;top:0;bottom:0;width:4px;background:var(--wc,var(--line-2))}
.wh{display:flex;align-items:center;gap:14px;padding:16px 16px 14px 20px;cursor:pointer}
.wh .meta{flex:1;min-width:0}
.wh .k{color:var(--gold);font-size:10px}
.wh h3{margin:6px 0 0;font:italic 700 20px/1.15 var(--serif);color:var(--sig);overflow-wrap:anywhere}
.wh h3.un{color:var(--faint);font-weight:600}
.wh .sub2{margin-top:5px;font-size:13px;color:var(--ink-2);overflow-wrap:anywhere}
.wh .sub2 i{font-family:var(--serif);color:var(--muted)}
.ring{flex:none;width:52px;height:52px;position:relative}
.ring svg{width:52px;height:52px;transform:rotate(-90deg)}
.ring .num{position:absolute;inset:0;display:grid;place-items:center;font:600 15px/1 var(--serif);color:var(--ink)}
.ring .num small{font:500 10px/1 var(--sans);color:var(--muted)}
.edit{flex:none;width:38px;height:38px;border-radius:50%;border:1px solid var(--line-2);background:#fff;display:grid;place-items:center;color:var(--sig)}
.edit svg{width:16px;height:16px}
.wg{display:grid;grid-template-columns:1fr;border-top:1px solid var(--line)}
.c{padding:16px 18px 18px 20px;min-width:0}
.c+.c{border-top:1px solid var(--line)}
.c h4{margin:0 0 12px;color:var(--sig);display:flex;align-items:center;gap:10px}
.c h4:after{content:"";flex:1;height:1px;background:linear-gradient(90deg,var(--line-2),transparent)}
.dl{display:grid;grid-template-columns:auto 1fr;gap:7px 14px;margin:0}
.dl dt{font:italic 600 13.5px/1.35 var(--serif);color:var(--ink)}
.dl dd{margin:0;font:600 13px/1.35 var(--sans);color:var(--gold-ink);text-align:right;display:flex;justify-content:flex-end;align-items:center;gap:6px}
.dl .sw{width:11px;height:11px;border-radius:50%;box-shadow:inset 0 0 0 1px rgba(0,0,0,.15)}
.st{display:grid;grid-template-columns:96px 1fr 62px;gap:10px;align-items:center;padding:3px 0}
.st .l{font:italic 600 13px/1.2 var(--serif)}
.st .v{font:600 12px/1 var(--sans);color:var(--gold-ink);text-align:right;white-space:nowrap}
.segs{display:flex;gap:3px}
.segs i{flex:1;height:7px;border-radius:4px;background:#EFE8DD}
.segs i.f{background:linear-gradient(180deg,var(--sig-hi),var(--sig))}
.st.na .l,.st.na .v{color:var(--faint)}
.nt{margin:0 0 11px}
.nt:last-child{margin-bottom:0}
.nt .l{display:block;font:italic 600 13.5px/1.2 var(--serif);color:var(--ink);margin-bottom:3px}
.nt p{margin:0;font-size:13.5px;line-height:1.5;color:var(--gold-ink)}
.q{display:flex;align-items:baseline;justify-content:space-between;gap:10px}
.q .big{font:italic 700 21px/1.1 var(--serif);color:var(--sig)}
.tags{display:flex;flex-wrap:wrap;gap:5px;margin:10px 0 12px}
.tag{font:600 10.5px/1 var(--sans);letter-spacing:.06em;text-transform:uppercase;padding:6px 8px;border-radius:6px;
  border:1px solid var(--line-2);color:var(--faint)}
.tag.on{border-color:transparent;background:var(--gold-tint);color:var(--gold-ink)}
.hr{height:1px;background:var(--line);margin:14px 0}
.ag{display:flex;align-items:baseline;justify-content:space-between}
.ag .lab{font-size:13.5px}
.ag .val{font:600 13px/1 var(--sans);color:var(--gold-ink)}
.gx{display:grid;grid-template-columns:64px 1fr 1fr;gap:6px 0;align-items:stretch}
.gx .gh{font:italic 600 11.5px/1 var(--serif);color:var(--muted);padding:0 9px 2px}
.gx .gh.a{color:var(--sig)}
.gx .gf{font:italic 600 13px/1.25 var(--serif);align-self:center}
.gx .gg,.gx .ga{font-size:13px;line-height:1.3;padding:8px 9px;background:#FAF7F2;overflow-wrap:break-word;min-width:0}
.gx .gg{border-radius:9px 0 0 9px;font-weight:600;color:var(--ink-2);position:relative;padding-right:22px}
.gx .gg.ok{background:var(--ok);color:var(--ok-ink)}
.gx .gg.no{background:var(--no);color:var(--no-ink)}
.gx .mk{position:absolute;right:8px;top:8px;font-size:12px}
.gx .ga{border-radius:0 9px 9px 0;font:italic 600 13px/1.3 var(--serif);color:var(--sig);border-left:1px solid rgba(255,255,255,.9)}
.empty{padding:60px 20px;text-align:center}
.empty h3{font:italic 700 22px/1.2 var(--serif);color:var(--sig);margin:0 0 6px}
.empty p{color:var(--muted);margin:0}
.list .wg{display:none}
.list .wh{padding-top:13px;padding-bottom:12px}

/* ======================================================================  responsive */
@media (max-width:520px){
  .mast .wrap{flex-direction:column;align-items:stretch;gap:12px}
  .mast h1{font-size:22px}
  .tabs{min-width:0}
  .idbar .grid{grid-template-columns:1fr auto}
  .idbar .grid .ld{grid-column:1 / -1}
  .row{grid-template-columns:1fr;gap:7px;padding:10px 0}
          .mast .lg{display:none}.mast .sm{display:inline}
  .mast{padding-top:calc(10px + env(safe-area-inset-top))}
  .mast .wrap{padding-bottom:12px;gap:10px}
  .tabs button{padding:9px 14px}
  .tools{position:static}
  .tools .wrap{gap:8px}
  .tools .f:nth-child(3){grid-column:1 / -1}
  .tools .f label{margin-bottom:4px}
  .idbar{padding-top:12px}
  .wh h3{font-size:18px}
  .ring,.ring svg{width:46px;height:46px}
}
@media (min-width:700px){
  .tools .wrap{grid-template-columns:1.2fr 1fr 1.2fr auto;align-items:end}
  .tools .acts{grid-column:auto}
  .wg{grid-template-columns:1fr 1fr}
  .c+.c{border-top:0}
  .c1,.c3{border-right:1px solid var(--line)}
  .c3{grid-column:1 / -1;border-right:0;border-top:1px solid var(--line) !important}
  .c4,.c5{border-top:1px solid var(--line) !important}
  .c4{border-right:1px solid var(--line)}
}
@media (min-width:1080px){
  .wrap{padding:0 28px}
  /* entry: compact header — date, number, open, label and status on one sticky row */
  .idbar{position:sticky;top:0;z-index:20;padding:10px 0;background:rgba(248,245,239,.9);backdrop-filter:saturate(1.6) blur(14px);
    -webkit-backdrop-filter:saturate(1.6) blur(14px);border-bottom:1px solid rgba(222,212,197,.7)}
  .idbar .grid{grid-template-columns:170px auto minmax(240px,360px) 1fr;gap:12px}
  .idbar .fld label{margin-bottom:5px}
  input[type=date],.stepper,#load{height:40px}
  .stepper button{height:38px}
  .idwho{display:flex;align-items:center;justify-content:flex-end;gap:10px;align-self:center;padding-top:14px;min-width:0}
  .idwho b{font:italic 700 20px/1 var(--serif);color:var(--sig);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
  .strip{display:none}
  /* entry: tighter rows, inline notes, less wrapping */
  .sec>header{padding:12px 18px 6px}
  .sec .body{padding:0 18px 14px}
  .row{grid-template-columns:118px 1fr;padding:5px 0}
  .opts{gap:5px}
  .opt{min-height:32px;padding:0 11px;font-size:13px}
  .seg{padding:2px}.seg .opt{min-height:30px;font-size:12.5px}
  .sub{margin:8px 0 0}
  .note{display:grid;grid-template-columns:118px 1fr;gap:10px;align-items:start;padding:5px 0}
  .note .lab{display:flex;flex-direction:column;align-items:flex-start;gap:8px;margin:9px 0 0}
  .note.pw{padding-top:8px}
  textarea{min-height:40px;padding:8px 11px;font-size:14px}
  .note input[type=text],.row input[type=text]{padding:8px 11px;font-size:14px}
  .gr{grid-template-columns:118px 1fr 1fr;gap:6px 10px}
  .gr.open{grid-template-columns:118px 1fr}
  .gr input{padding:8px 11px;font-size:14px}
  .scoreline{margin-top:10px;padding-top:10px}
  .openrow{margin:6px 0 6px}
  /* entry: whole wine on one screen */
  #entryMain.wrap{display:grid;grid-template-columns:1fr 1fr;gap:16px;align-items:start;padding-top:14px}
  .col{display:flex;flex-direction:column;gap:16px}
  .sec{margin:0}
  .sec .body{display:block !important;animation:none !important}
  .sec>header{cursor:default}
  .sec>header .chev,.sec .next,.sec>header .s{display:none}
  .bar .wrap{justify-content:flex-end}
  .bar .btn{flex:0 0 190px}.bar .btn.pri{flex:0 0 270px}
  /* summary: one row per wine, five columns */
  .wg{grid-template-columns:.95fr 1fr 1.45fr 1.3fr 1.3fr}
  .c h4{letter-spacing:.14em}
  .sts{display:block}.sts .st{grid-template-columns:1fr auto;gap:4px 8px;padding:3px 0 5px}
  .sts .st .segs{grid-column:1 / -1;grid-row:2}.sts .st .v{grid-column:2;grid-row:1}
  .gx{grid-template-columns:1fr 1fr;gap:0}
  .gx>span:first-child{display:none}
  .gx .gh{padding-bottom:6px}
  .gx .gf{grid-column:1 / -1;font-size:12px;color:var(--muted);margin:8px 0 3px}
  .gx.one{grid-template-columns:1fr}.gx.one>span:first-child{display:block}.gx.one .gf:first-child{margin-top:0}
  .c{border-top:0 !important;border-right:1px solid var(--line)}
  .c3{grid-column:auto;border-right:1px solid var(--line)}
  .c5{border-right:0}
  .wh{cursor:default}
}

/* ======================================================================  print: US Letter landscape, 3 wines a page */
/* ======================================================================  PRINT  (dedicated, pre-paginated document) */
#printRoot{display:none}
#printMeasure{position:absolute;left:-20000px;top:0;visibility:hidden;pointer-events:none}
.pr{width:988px;font-family:var(--sans);color:var(--ink);background:#fff;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.pr *{-webkit-print-color-adjust:exact;print-color-adjust:exact}
.pr table{border-collapse:collapse;width:100%}
.pr .phd{border-bottom:1.5px solid var(--sig);margin:0 0 8px}
.pr .phd td{padding:0 0 5px;vertical-align:bottom}
.pr .phd .ttl{font:italic 700 18px/1 var(--serif);color:var(--sig)}
.pr .phd .mt{font:500 9px/1.2 var(--sans);color:var(--muted);text-align:right;letter-spacing:.02em}
.pr .pc{border:1px solid #E3DACB;border-left:4px solid var(--wc,#DED4C5);border-radius:7px;margin:0 0 8px;overflow:hidden;
  break-inside:avoid;page-break-inside:avoid;background:#fff}
.pr .pch td{padding:6px 10px 5px 11px;vertical-align:middle}
.pr .pch .k{font:600 7.5px/1 var(--sans);letter-spacing:.18em;text-transform:uppercase;color:var(--gold);margin-right:8px}
.pr .pch .tt{font:italic 700 14px/1.15 var(--serif);color:var(--sig);margin-right:8px}
.pr .pch .tt.un{color:var(--faint)}
.pr .pch .sb{font:500 9.5px/1.3 var(--sans);color:var(--ink-2)}
.pr .pch .sc{width:90px;text-align:right;white-space:nowrap}
.pr .pch .sc span{display:inline-block;font:600 9px/1 var(--sans);color:var(--gold-ink);background:var(--gold-tint);border-radius:999px;padding:4px 8px}
.pr .pt{table-layout:fixed;border-top:1px solid var(--line)}
.pr .pt>tbody>tr>td{vertical-align:top;padding:6px 9px 7px;border-left:1px solid var(--line);overflow-wrap:break-word;word-wrap:break-word;
  -webkit-hyphens:manual;hyphens:manual}
.pr .pt>tbody>tr>td:first-child{border-left:0}
.pr h4{margin:0 0 5px;font:600 7.5px/1 var(--sans);letter-spacing:.18em;text-transform:uppercase;color:var(--sig)}
.pr .kv td{font-size:9.5px;line-height:1.3;padding:1px 0;vertical-align:top}
.pr .kv td.l{font:italic 600 9.5px/1.3 var(--serif);color:var(--ink);padding-right:6px}
.pr .kv td.v{font-weight:600;color:var(--gold-ink);text-align:right}
.pr .dot{display:inline-block;width:7px;height:7px;border-radius:50%;margin-right:4px;vertical-align:0;box-shadow:inset 0 0 0 .5px rgba(0,0,0,.25)}
.pr .ps{margin:0 0 3px}
.pr .ps td{font-size:9px;line-height:1.2;padding:0}
.pr .ps td.l{font:italic 600 9.5px/1.2 var(--serif)}
.pr .ps td.v{font-weight:600;color:var(--gold-ink);text-align:right;white-space:nowrap}
.pr .ps.na td{color:var(--faint)}
.pr .pbar{table-layout:fixed;border-collapse:separate;border-spacing:2px 0;margin:2px -2px 0;width:calc(100% + 4px)}
.pr .pbar td{height:4px;padding:0;border-radius:2px;background:#EFE8DD}
.pr .pbar td.f{background:var(--sig)}
.pr .nt{margin:0 0 4px}
.pr .nt .l{display:block;font:italic 600 9.5px/1.2 var(--serif);color:var(--ink);margin:0 0 1px}
.pr .nt p{margin:0;font-size:9.5px;line-height:1.32;color:var(--gold-ink)}
.pr .big{font:italic 700 13px/1.15 var(--serif);color:var(--sig);margin:0 0 4px}
.pr .tags{margin:0 0 5px;line-height:1.9}
.pr .tag{display:inline-block;font:600 6.8px/1 var(--sans);letter-spacing:.06em;text-transform:uppercase;padding:3px 4px;margin:0 2px 0 0;
  border-radius:4px;border:.75px solid var(--line-2);color:var(--faint);white-space:nowrap}
.pr .tag.on{border-color:transparent;background:var(--gold-tint);color:var(--gold-ink)}
.pr .hr{height:1px;background:var(--line);margin:5px 0}
.pr .gt{table-layout:fixed}
.pr .gt th{font:italic 600 8px/1 var(--serif);color:var(--muted);text-align:left;padding:0 5px 3px}
.pr .gt th.a{color:var(--sig)}
.pr .gt td{font-size:9px;line-height:1.25;padding:3px 5px;vertical-align:top;border-top:2px solid #fff;overflow-wrap:break-word;word-wrap:break-word}
.pr .gt td.f{font:italic 600 9px/1.25 var(--serif);padding-left:0}
.pr .gt td.g{background:#FAF7F2;font-weight:600;color:var(--ink-2);border-radius:5px 0 0 5px}
.pr .gt td.g.ok{background:var(--ok);color:var(--ok-ink)}
.pr .gt td.g.no{background:var(--no);color:var(--no-ink)}
.pr .gt td.ac{background:#FAF7F2;font:italic 600 9px/1.25 var(--serif);color:var(--sig);border-left:1px solid #fff;border-radius:0 5px 5px 0}
.pr .mk{font-weight:700;margin-left:3px}
.pr .hint{font:italic 500 9px/1.3 var(--serif);color:var(--muted)}
@media (min-width:1400px){ .wrap{max-width:1560px} }
@media print{
  @page{size:letter landscape;margin:.3in .35in}
  html,body{background:#fff !important;padding:0 !important}
  body>*{display:none !important}
  body>#printRoot{display:block !important}
  .ppage{break-after:page;page-break-after:always;break-inside:avoid}
  .ppage:last-child{break-after:auto;page-break-after:auto}
}
</style>
</head>
<body>

<div class="mast"><div class="wrap">
  <div class="brand"><div class="eyebrow"><span class="lg">WSET Level 4 · Systematic Approach to Tasting</span><span class="sm">WSET Level 4 · SAT</span></div><h1>Blind Tasting Notes</h1></div>
  <div class="sp"></div>
  <div class="tabs" id="tabs" role="tablist" data-on="entry"><span class="thumb"></span>
    <button type="button" role="tab" data-view="entry" aria-selected="true">Entry</button>
    <button type="button" role="tab" data-view="summary" aria-selected="false">Summary</button>
  </div>
</div></div>

<!-- ============================================================ ENTRY -->
<div id="entryView">
  <div class="idbar"><div class="wrap"><div class="grid">
    <div class="fld"><label class="eyebrow" for="date">Date</label><input type="date" id="date"></div>
    <div class="fld"><label class="eyebrow">Wine #</label><div class="stepper"><button type="button" id="noDn" aria-label="Previous number">−</button><span id="no">1</span><button type="button" id="noUp" aria-label="Next number">+</button></div></div>
    <div class="fld ld"><label class="eyebrow" for="load">Open a saved wine</label><select id="load"><option value="">Choose…</option></select></div>
    <div class="idwho"><b id="who2">Wine #1</b><span class="pill" id="state2">New</span></div>
  </div></div></div>
  <div class="strip"><div class="wrap"><b id="who">Wine #1</b><span class="pill" id="state">New</span></div></div>
  <main class="wrap" id="entryMain"><div class="loading">Opening your tasting log…</div></main>
  <div class="foot">Blind Tasting Notes · __VER__</div>
  <div class="bar"><div class="wrap">
    <button class="btn" id="newBtn" type="button">New Wine</button>
    <button class="btn pri" id="saveBtn" type="button">Save Wine</button>
  </div></div>
</div>

<!-- ============================================================ SUMMARY -->
<div id="summaryView" class="hidden">
  <div class="tools"><div class="wrap">
    <div class="f"><label class="eyebrow" for="fField">Filter</label><select id="fField"></select></div>
    <div class="f"><label class="eyebrow" for="fValue">Show</label><select id="fValue"></select></div>
    <div class="f"><label class="eyebrow" for="sField">Sort by</label><select id="sField"></select></div>
    <div class="acts">
      <button class="ghost ord" id="ord" type="button" data-desc="0" title="Sort order"><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M8 3v10M4 9l4 4 4-4"/></svg><span>Ascending</span></button>
      <div class="dens" role="group" aria-label="Density"><button type="button" data-d="full" class="on">Detail</button><button type="button" data-d="list">List</button></div>
      <span class="sp"></span>
      <button class="ghost" id="printBtn" type="button" title="Print or save as PDF"><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"><path d="M4 6V2h8v4M4 12H2.5V6.5h11V12H12M4 9.5h8V14H4z"/></svg>Print</button>
    </div>
  </div></div>
  <div class="wrap">
    <div class="showing" id="showing"></div>
    <div class="wines" id="wines"><div class="loading">Opening your tasting log…</div></div>
    <div class="foot"><a id="sheetLink" href="#" target="_blank" rel="noopener">Open the Google Sheet</a> · __VER__</div>
  </div>
</div>

<div class="toast" id="toast"></div>
<div id="printMeasure" class="pr" aria-hidden="true"></div>
<div id="printRoot" class="pr" aria-hidden="true"></div>
<div class="modal" id="modal"><div class="box"><p id="mMsg"></p><div class="acts">
  <button class="btn" id="mNo" type="button">Cancel</button><button class="btn pri" id="mYes" type="button">OK</button></div></div></div>
<datalist id="dl-grape"></datalist><datalist id="dl-country"></datalist><datalist id="dl-region"></datalist>

<script>__LOGIC__</script>
<script>
var BOOT = __BOOT__;
var S = {}, ALL = [], WINES = [], LISTS = {}, URLS = {};
var rec = {}, orig = null, dirty = false, openSec = 0, view = 'entry';
var SUM = { field: '(no filter)', value: '(all)', sort: 'Date & Wine #', desc: false, dens: 'full' };
var SW = {'Lemon-Green':'#D6DC7A','Lemon':'#F1E27E','Gold':'#E2B64A','Amber':'#C98A2E','Pink':'#F2B3C1','Pink-Orange':'#F0A27F',
  'Orange':'#E5843C','Purple':'#4E1A45','Ruby':'#8C1C33','Garnet':'#772331','Tawny':'#9C5530','Brown':'#6E4325'};
var SHORT = {'Medium(-)':'Med −','Medium(+)':'Med +','Medium':'Med','Medium-Dry':'Med-Dry','Medium-Sweet':'Med-Sweet',
  'Hazy (Faulty?)':'Hazy','Unclean (Faulty?)':'Unclean','Pronounced':'Pron.','Fully Developed':'Fully Dev.'};
var LONG = {'Medium(-)':'Medium (−)','Medium(+)':'Medium (+)'};
var DRAFT_KEY = 'btn-entry-draft', SUM_KEY = 'btn-summary-view';
var WIDE = window.matchMedia('(min-width: 1080px)');
var CHEV = '<svg class="chev" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M8 5l5 5-5 5"/></svg>';
var PEN = '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M10.5 2.5l3 3L6 13H3v-3z"/></svg>';

function $(id){ return document.getElementById(id); }
function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
function api(fn){ var args = [].slice.call(arguments, 1);
  return new Promise(function(res, rej){ google.script.run.withSuccessHandler(res).withFailureHandler(rej)[fn].apply(null, args); }); }
function sh(v){ return SHORT[v] || v; }
function lg(v){ return LONG[v] || v; }
function store(k, v){ try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
function recall(k){ try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch (e) { return null; } }

/* ====================================================================== views */
function setView(v){
  view = v;
  $('tabs').setAttribute('data-on', v);
  [].forEach.call(document.querySelectorAll('#tabs button'), function(b){ b.setAttribute('aria-selected', String(b.getAttribute('data-view') === v)); });
  $('entryView').classList.toggle('hidden', v !== 'entry');
  $('summaryView').classList.toggle('hidden', v !== 'summary');
  if (v === 'summary') renderSummary();
  else [].forEach.call(document.querySelectorAll('textarea'), grow);
  window.scrollTo(0, 0);
}
$('tabs').addEventListener('click', function(e){ var b = e.target.closest('button'); if (b) setView(b.getAttribute('data-view')); });

/* ====================================================================== ENTRY: definition */
function F(){ return [
  { t:'Appearance & Nose', sum:function(){ return [rec.clarity, [rec.appInt, rec.color].filter(Boolean).join(' '), rec.noseInt && ('Nose ' + rec.noseInt), rec.development].filter(Boolean).join(' · '); },
    items:[ ['sub','Appearance'], ['opts','clarity','Clarity',S.clarity], ['opts','appInt','Intensity',S.appInt,'seg'],
      ['opts','type','Wine Type',S.type], ['color'], ['note','appNotes','Appearance Notes','Legs, deposit, rim, bubbles…'],
      ['sub','Nose'], ['opts','condition','Condition',S.condition], ['opts','noseInt','Intensity',S.intensity,'seg'],
      ['opts','development','Development',S.development], ['note','aromas','Aromas','Primary · secondary · tertiary'],
      ['note','noseNotes','Nose Comments','Overall impression, how it evolves in the glass, anything that stands out…'] ] },
  { t:'Structure & Palate', sum:function(){ var a=[]; if(rec.sweetness)a.push(rec.sweetness); if(rec.acidity)a.push('Acid '+sh(rec.acidity));
      if(rec.tannin)a.push('Tan '+sh(rec.tannin)); if(rec.alcohol)a.push('Alc '+sh(rec.alcohol)); if(rec.body)a.push('Body '+sh(rec.body));
      if(rec.finish)a.push(rec.finish+' finish'); return a.join(' · '); },
    items:[ ['opts','sweetness','Sweetness',S.sweetness], ['opts','acidity','Acidity',S.five,'seg'], ['opts','tannin','Tannin',S.five,'seg'],
      ['text','tanNature','Tannin Nature','Ripe, fine-grained, grippy, green…'], ['opts','alcohol','Alcohol',S.alcohol,'seg'],
      ['opts','body','Body',S.body,'seg'], ['opts','flavInt','Flavor Intensity',S.intensity,'seg'], ['opts','finish','Finish',S.finish,'seg'],
      ['note','flavors','Flavors','What the palate shows',true], ['note','palate','Palate Notes','Texture, pétillance, residual sugar…'] ] },
  { t:'Quality & Aging', sum:function(){ return [rec.quality, rec.aging && (rec.aging==='Suitable'?'Suitable for aging':'Not for aging')].filter(Boolean).join(' · '); },
    items:[ ['opts','quality','Quality',S.quality], ['multi','blic','Why (BLIC)',S.blic], ['note','qReason','Quality Reasoning','Balance, length, intensity, complexity…'],
      ['opts','aging','Bottle Aging',S.aging], ['note','aReason','Aging Reasoning','Structure, fruit, development…'] ] },
  { t:'Guess → Reveal', sum:function(){ if (rec.open) return ['Tasted open', rec.aGrape].filter(Boolean).join(' · '); var s = score(); return [rec.gGrape, s ? s.hits + ' of 4' : ''].filter(Boolean).join(' · '); },
    items:[ ['guess'] ] }
]; }

/* ====================================================================== ENTRY: render */
function renderEntry(){
  var defs = F();
  var secs = defs.map(function(sec, i){
    return '<section class="sec' + (i === openSec ? ' open' : '') + '" data-i="' + i + '"><header><span class="n">' + ['01','02','03','04'][i] +
      '</span><span class="t">' + sec.t + '</span><span class="s" id="sum' + i + '"></span>' + CHEV + '</header>' +
      '<div class="body">' + sec.items.map(item).join('') +
      (i < 3 ? '<div class="next"><button type="button" data-next="' + (i + 1) + '">Next · ' + defs[i + 1].t + '</button></div>' : '') +
      '</div></section>';
  });
  $('entryMain').innerHTML = '<div class="col">' + secs[0] + secs[1] + '</div><div class="col">' + secs[2] + secs[3] + '</div>';
  [].forEach.call(document.querySelectorAll('textarea'), grow);
  refreshSums(); paintScore();
}
function item(it){
  var k = it[1];
  if (it[0] === 'sub') return '<div class="sub eyebrow">' + it[1] + '</div>';
  if (it[0] === 'opts' || it[0] === 'multi') return '<div class="row"><div class="lab">' + it[2] + '</div><div class="' + (it[4] === 'seg' ? 'seg' : 'opts') +
    '" data-k="' + k + '" data-multi="' + (it[0] === 'multi' ? 1 : 0) + '">' + it[3].map(function(v){ return opt(k, v, it[0] === 'multi'); }).join('') + '</div></div>';
  if (it[0] === 'color') return colorRow();
  if (it[0] === 'note') return '<label class="note"><span class="lab">' + it[2] +
    (it[4] ? '<button type="button" class="mini" id="sameNose">Same as nose</button>' : '') + '</span><textarea data-k="' + k +
    '" rows="1" placeholder="' + esc(it[3]) + '">' + esc(rec[k]) + '</textarea></label>';
  if (it[0] === 'text') return '<div class="row"><div class="lab">' + it[2] + '</div><input type="text" data-k="' + k + '" value="' + esc(rec[k]) +
    '" placeholder="' + esc(it[3]) + '"></div>';
  if (it[0] === 'guess') return guessBlock();
  return '';
}
function isOn(k, v, multi){ return multi ? (rec[k] || '').split(/\\s*,\\s*/).indexOf(v) >= 0 : rec[k] === v; }
function opt(k, v, multi){
  var dot = SW[v] ? '<span class="dot" style="background:' + SW[v] + '"></span>' : '';
  return '<button type="button" class="opt' + (isOn(k, v, multi) ? ' on' : '') + '" data-v="' + esc(v) + '" title="' + esc(v) + '">' + dot + esc(sh(v)) + '</button>';
}
function colorList(){ return rec.type === 'White' ? S.white : rec.type === 'Rosé' ? S.rose : rec.type === 'Red' ? S.red : null; }
function colorRow(){
  var list = colorList();
  return '<div class="row" id="colorRow"><div class="lab">Color</div>' + (list ?
    '<div class="opts" data-k="color" data-multi="0">' + list.map(function(v){ return opt('color', v, false); }).join('') + '</div>' :
    '<div class="hint">Choose the wine type first</div>') + '</div>';
}
var OPEN = 'Tasted Open, Not Blind';
function guessBlock(){
  var open = !!rec.open;
  var rows = [['Grape','gGrape','aGrape','grape'],['Country','gCountry','aCountry','country'],['Region','gRegion','aRegion','region'],['Vintage','gVintage','aVintage','']];
  var h = '<div id="guessWrap"><div class="openrow"><button type="button" class="opt tog' + (open ? ' on' : '') + '" id="openBtn" aria-pressed="' + open + '">' +
    '<span class="box">' + (open ? '✓' : '') + '</span>' + OPEN + '</button>' +
    '<span class="hint">' + (open ? 'No guess, no score' : 'Leave off for a blind tasting') + '</span></div>';
  h += '<div class="gr' + (open ? ' open' : '') + '"><span></span>' + (open ? '' : '<span class="h eyebrow">My Guess</span>') + '<span class="h a eyebrow">Actual</span>';
  rows.forEach(function(r){ h += '<span class="lab">' + r[0] + '</span>' + (open ? '' : inp(r[1], r[3])) + inp(r[2], r[3]); });
  return h + '</div><div class="note pw"><span class="lab">Producer / Wine Name</span>' +
    '<input type="text" data-k="producer" value="' + esc(rec.producer) + '" placeholder="' + (open ? 'Producer and wine' : 'After the reveal') + '"></div>' +
    '<div class="scoreline">' + (open ? '<b>Tasted open</b><span class="ns">Not scored</span>' : '<b>Score</b><span id="score">—</span>') + '</div></div>';
}
function inp(k, dl){
  return '<input type="text" data-k="' + k + '" value="' + esc(rec[k]) + '"' + (dl ? ' list="dl-' + dl + '"' : ' inputmode="numeric"') +
    ' autocomplete="off" autocapitalize="words">';
}

/* ====================================================================== ENTRY: state */
function low(v){ return String(v || '').trim().toLowerCase(); }
function score(){
  if (rec.open) return null;
  var pairs = [['gGrape','aGrape'],['gCountry','aCountry'],['gRegion','aRegion'],['gVintage','aVintage']], of = 0, hits = 0, per = [];
  pairs.forEach(function(p){ if (!low(rec[p[1]])) { per.push(null); return; } of++; var h = low(rec[p[0]]) === low(rec[p[1]]); if (h) hits++; per.push(h); });
  return of ? { hits: hits, per: per } : null;
}
function paintScore(){
  var s = score(), el = $('score'); if (!el) return;
  el.textContent = s ? s.hits + ' of 4' : '—';
  ['gGrape','gCountry','gRegion','gVintage'].forEach(function(k, i){
    var e = document.querySelector('input[data-k="' + k + '"]'); if (!e) return;
    e.classList.remove('hit', 'miss');
    if (s && s.per[i] !== null && low(rec[k])) e.classList.add(s.per[i] ? 'hit' : 'miss');
  });
}
function refreshSums(){
  F().forEach(function(sec, i){ var e = $('sum' + i); if (!e) return;
    e.textContent = (!WIDE.matches && !e.closest('.sec').classList.contains('open')) ? sec.sum() : ''; });
}
function label(){ var d = rec.date ? rec.date.split('-') : null;
  return (d ? (+d[1]) + '/' + (+d[2]) + '/' + d[0].slice(2) + ', ' : '') + 'Wine #' + (rec.wineNo || '?'); }
function setState(kind){
  ['state','state2'].forEach(function(id){ var p = $(id);
    p.className = 'pill' + (kind === 'dirty' ? ' dirty' : kind === 'saved' ? ' saved' : '');
    p.textContent = kind === 'dirty' ? 'Unsaved changes' : kind === 'saved' ? 'Saved' : orig ? 'Saved' : 'New'; });
}
function setWho(){ $('who').textContent = label(); $('who2').textContent = label(); }
function touch(){ dirty = true; setState('dirty'); setWho(); store(DRAFT_KEY, { rec: rec, orig: orig, t: Date.now() }); }
function clearDraft(){ try { localStorage.removeItem(DRAFT_KEY); } catch (e) {} }
function today(){ return BOOT.today || new Date().toISOString().slice(0, 10); }
function nextNo(date){ var m = 0; WINES.forEach(function(w){ if (w.d === date) m = Math.max(m, w.n); }); return m + 1; }
function syncId(){ $('date').value = rec.date || ''; $('no').textContent = rec.wineNo || 1; setWho(); }
function show(r, o, isDirty){ rec = r; orig = o; dirty = !!isDirty; openSec = 0; syncId(); renderEntry(); setState(isDirty ? 'dirty' : ''); $('load').value = ''; }

/* ====================================================================== ENTRY: events */
document.addEventListener('click', function(e){
  if (e.target.closest('#openBtn')) {
    rec.open = rec.open ? '' : OPEN;
    $('guessWrap').outerHTML = guessBlock(); paintScore(); touch(); return;
  }
  var c = e.target.closest('.opt');
  if (c && c.closest('#entryMain')) {
    var box = c.parentNode, k = box.getAttribute('data-k'), v = c.getAttribute('data-v'), multi = box.getAttribute('data-multi') === '1';
    if (multi) {
      var cur = (rec[k] || '').split(/\\s*,\\s*/).filter(Boolean), i = cur.indexOf(v);
      if (i >= 0) cur.splice(i, 1); else cur.push(v);
      rec[k] = S[k] ? S[k].filter(function(x){ return cur.indexOf(x) >= 0; }).join(', ') : cur.join(', ');
      c.classList.toggle('on');
    } else {
      rec[k] = rec[k] === v ? '' : v;
      [].forEach.call(box.children, function(b){ b.classList.toggle('on', b.getAttribute('data-v') === rec[k]); });
      if (k === 'type') { var ok = colorList() || []; if (ok.indexOf(rec.color) < 0) rec.color = ''; $('colorRow').outerHTML = colorRow(); }
    }
    touch(); return;
  }
  var h = e.target.closest('.sec>header');
  if (h) { if (WIDE.matches) return; var sec = h.parentNode, si = +sec.getAttribute('data-i'); openOnly(sec.classList.contains('open') ? -1 : si); return; }
  var nx = e.target.closest('[data-next]');
  if (nx) { openOnly(+nx.getAttribute('data-next')); return; }
  if (e.target.id === 'sameNose') {
    e.preventDefault();
    var t = document.querySelector('textarea[data-k="flavors"]'), a = (rec.aromas || '').trim();
    if (!a) { toast('Add your aromas first'); return; }
    rec.flavors = rec.flavors && rec.flavors.trim() ? rec.flavors.trim() + ' ' + a : a;
    t.value = rec.flavors; grow(t); t.focus(); t.setSelectionRange(t.value.length, t.value.length); touch(); return;
  }
});
function openOnly(i){
  openSec = i;
  [].forEach.call(document.querySelectorAll('.sec'), function(s){ s.classList.toggle('open', +s.getAttribute('data-i') === i); });
  refreshSums();
  if (i >= 0) { var s = document.querySelector('.sec[data-i="' + i + '"]');
    var y = s.getBoundingClientRect().top + window.scrollY - document.querySelector('.strip').offsetHeight - 8;
    window.scrollTo({ top: Math.max(0, y), behavior: 'smooth' }); }
  [].forEach.call(document.querySelectorAll('.sec.open textarea'), grow);
}
document.addEventListener('input', function(e){
  var k = e.target.getAttribute && e.target.getAttribute('data-k'); if (!k) return;
  rec[k] = e.target.value; if (e.target.tagName === 'TEXTAREA') grow(e.target);
  if (/^[ga](Grape|Country|Region|Vintage)$/.test(k)) paintScore();
  touch();
});
function grow(t){ if (!t.offsetParent) return; t.style.height = 'auto'; t.style.height = Math.max(48, t.scrollHeight + 2) + 'px'; }
WIDE.addEventListener && WIDE.addEventListener('change', function(){ [].forEach.call(document.querySelectorAll('textarea'), grow); refreshSums(); });
$('date').addEventListener('change', function(){ rec.date = this.value; if (!orig) { rec.wineNo = nextNo(rec.date); $('no').textContent = rec.wineNo; } touch(); });
$('noUp').onclick = function(){ rec.wineNo = (+rec.wineNo || 0) + 1; $('no').textContent = rec.wineNo; touch(); };
$('noDn').onclick = function(){ rec.wineNo = Math.max(1, (+rec.wineNo || 1) - 1); $('no').textContent = rec.wineNo; touch(); };
$('load').addEventListener('change', function(){
  var v = this.value; if (!v) return; var p = v.split('|');
  guard('Open ' + this.options[this.selectedIndex].text + '?').then(function(go){ if (go) openWine(p[0], +p[1]); else $('load').value = ''; });
});
$('newBtn').onclick = function(){ guard('Start a new wine?').then(function(go){ if (!go) return; var d = today(); clearDraft(); show({ date: d, wineNo: nextNo(d) }, null, false); window.scrollTo(0, 0); }); };
$('saveBtn').onclick = function(){ save(false); };

function guard(q){
  if (!dirty) return Promise.resolve(true);
  return ask('You have unsaved changes to ' + label() + '. ' + q + ' Those changes will be lost.', 'Discard changes', 'Keep editing');
}
function ask(msg, yes, no){
  return new Promise(function(res){
    $('mMsg').textContent = msg; $('mYes').textContent = yes || 'OK'; $('mNo').textContent = no || 'Cancel'; $('modal').classList.add('show');
    $('mYes').onclick = function(){ $('modal').classList.remove('show'); res(true); };
    $('mNo').onclick = function(){ $('modal').classList.remove('show'); res(false); };
  });
}
function toast(t){ var e = $('toast'); e.textContent = t; e.classList.add('show'); clearTimeout(toast.h); toast.h = setTimeout(function(){ e.classList.remove('show'); }, 2600); }

function openWine(d, n){
  toast('Opening…');
  return api('appLoad', d, n).then(function(r){
    if (!r) { toast('That wine was not found'); return; }
    clearDraft(); show(r, { date: r.date, wineNo: r.wineNo }, false); window.scrollTo(0, 0); toast('Opened ' + label());
  }).catch(fail);
}
function save(force){
  if (!rec.date) { toast('Choose a date first'); return; }
  if (!rec.wineNo) { toast('Set the wine number'); return; }
  var b = $('saveBtn'); b.disabled = true; b.textContent = 'Saving…';
  api('appSave', rec, orig, force).then(function(r){
    b.disabled = false; b.textContent = 'Save Wine';
    if (r.conflict) return ask(r.conflict + ' Replace it with this note?', 'Replace', 'Cancel').then(function(go){ if (go) save(true); });
    setData(r.all);
    orig = { date: rec.date, wineNo: rec.wineNo }; dirty = false; clearDraft(); setState('saved');
    toast('Saved ' + label());
  }).catch(function(err){ b.disabled = false; b.textContent = 'Save Wine'; fail(err); });
}

/* ---- sign-in expiry (HTTP 401) */
function isAuth(err){ return /401|403|authoriz|sign.?in|NetworkError|Connection/i.test(String(err && err.message || err)); }
function fail(err){ if (isAuth(err)) { signInExpired(); return; } toast('Something went wrong: ' + (err && err.message ? err.message : err)); }
function signInExpired(){
  store(DRAFT_KEY, { rec: rec, orig: orig, t: Date.now() });
  var was = dirty; dirty = false;
  ask('Your Google sign-in for this page timed out (this happens when it sits open for a while). Your note is kept on this device and returns after a reload — then tap Save again.', 'Reload now', 'Not yet')
    .then(function(go){ if (go) reloadApp(); else dirty = was; });
}
function reloadApp(){
  var u = BOOT.self || '';
  if (u) { try { window.open(u + (view === 'summary' ? '?view=summary' : ''), '_top'); return; } catch (e) {} }
  try { window.top.location.reload(); } catch (e) { location.reload(); }
}
var lastSeen = Date.now();
document.addEventListener('visibilitychange', function(){
  if (document.visibilityState !== 'visible') { lastSeen = Date.now(); return; }
  if (Date.now() - lastSeen > 20 * 60 * 1000) api('appPing').catch(function(err){ if (isAuth(err)) signInExpired(); });
  lastSeen = Date.now();
});
window.addEventListener('beforeunload', function(e){ if (dirty) { e.preventDefault(); e.returnValue = ''; } });

/* ====================================================================== data */
function setData(all){
  ALL = all || [];
  WINES = ALL.filter(function(w){ return w.ymd && w.wineNo !== ''; })
    .map(function(w){ return { d: w.ymd, n: Number(w.wineNo), label: w.label, producer: w.producer }; })
    .sort(function(a, b){ return a.d < b.d ? 1 : a.d > b.d ? -1 : b.n - a.n; });
  var pick = function(keys){ var seen = {};
    ALL.forEach(function(w){ keys.forEach(function(k){ var v = String(w[k] || '').trim(); if (v && !seen[v.toLowerCase()]) seen[v.toLowerCase()] = v; }); });
    return Object.keys(seen).map(function(k){ return seen[k]; }).sort(function(a, b){ return a.localeCompare(b); }); };
  LISTS = { grape: pick(['gGrape','aGrape']), country: pick(['gCountry','aCountry']), region: pick(['gRegion','aRegion']) };
  $('load').innerHTML = '<option value="">Choose…</option>' + WINES.map(function(w){
    return '<option value="' + w.d + '|' + w.n + '">' + esc(w.label + (w.producer ? ' — ' + w.producer : '')) + '</option>'; }).join('');
  ['grape','country','region'].forEach(function(k){
    $('dl-' + k).innerHTML = (LISTS[k] || []).map(function(v){ return '<option value="' + esc(v) + '">'; }).join(''); });
  if (view === 'summary') renderSummary(); else summaryStale = true;
}
var summaryStale = true;

/* ====================================================================== SUMMARY */
function fillSummaryControls(){
  $('fField').innerHTML = FILTERS.map(function(f){ return '<option>' + esc(f[0]) + '</option>'; }).join('');
  $('sField').innerHTML = SORTS.map(function(s){ return '<option>' + esc(s[0]) + '</option>'; }).join('');
}
function fillValues(){
  var opts = filterOptions(ALL, SUM.field);
  if (opts.indexOf(SUM.value) < 0) SUM.value = '(all)';
  $('fValue').innerHTML = opts.map(function(v){ return '<option>' + esc(v) + '</option>'; }).join('');
  $('fValue').value = SUM.value; $('fValue').disabled = SUM.field === '(no filter)';
}
function syncControls(){
  $('fField').value = SUM.field; fillValues(); $('sField').value = SUM.sort;
  $('ord').setAttribute('data-desc', SUM.desc ? '1' : '0'); $('ord').querySelector('span').textContent = SUM.desc ? 'Descending' : 'Ascending';
  [].forEach.call(document.querySelectorAll('.dens button'), function(b){ b.classList.toggle('on', b.getAttribute('data-d') === SUM.dens); });
}
$('fField').onchange = function(){ SUM.field = this.value; SUM.value = '(all)'; fillValues(); store(SUM_KEY, SUM); renderSummary(); };
$('fValue').onchange = function(){ SUM.value = this.value; store(SUM_KEY, SUM); renderSummary(); };
$('sField').onchange = function(){ SUM.sort = this.value; store(SUM_KEY, SUM); renderSummary(); };
$('ord').onclick = function(){ SUM.desc = !SUM.desc; syncControls(); store(SUM_KEY, SUM); renderSummary(); };
document.querySelector('.dens').onclick = function(e){ var b = e.target.closest('button'); if (!b) return; SUM.dens = b.getAttribute('data-d'); syncControls(); store(SUM_KEY, SUM); renderSummary(); };
$('printBtn').onclick = function(){
  var go = function(){ buildPrint(); setTimeout(function(){ window.print(); }, 60); };
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(go); else go();
};
window.addEventListener('beforeprint', function(){ if (!buildPrint.fresh) buildPrint(); });
window.addEventListener('afterprint', function(){ buildPrint.fresh = false; });
$('wines').addEventListener('click', function(e){
  var ed = e.target.closest('.edit');
  if (ed) { e.stopPropagation(); var p = ed.getAttribute('data-w').split('|');
    guard('Open ' + ed.getAttribute('data-l') + '?').then(function(go){ if (!go) return; setView('entry'); openWine(p[0], +p[1]); }); return; }
  var hd = e.target.closest('.wh');
  if (hd && !WIDE.matches && SUM.dens === 'full') hd.parentNode.classList.toggle('list');
});

function renderSummary(){
  summaryStale = false;
  var wines = applyFilterSort(ALL, SUM.field, SUM.value, SUM.sort, SUM.desc ? 'Descending' : 'Ascending');
  var filtered = SUM.field !== '(no filter)' && SUM.value !== '(all)';
  $('showing').innerHTML = (filtered ? 'Showing <b>' + esc(SUM.value) + '</b> · ' + esc(SUM.field) + ' · ' + wines.length + ' of ' + ALL.length + ' wines' :
    'All ' + ALL.length + ' wine' + (ALL.length === 1 ? '' : 's')) + ' · sorted by ' + esc(SUM.sort.toLowerCase());
  $('wines').className = 'wines' + (SUM.dens === 'list' ? ' list' : '');
  $('wines').innerHTML = wines.length ? wines.map(card).join('') :
    '<div class="empty card"><h3>No wines to show</h3><p>' + (ALL.length ? 'Nothing matches this filter.' : 'Your first saved wine will appear here.') + '</p></div>';
}

function ring(w){
  if (w.open) return '<div class="openbadge" title="Tasted open — not scored">Open</div>';
  var r = 21, c = 2 * Math.PI * r, f = w.score === '' ? 0 : Number(w.score) / 4;
  return '<div class="ring" title="Score"><svg viewBox="0 0 52 52"><circle cx="26" cy="26" r="' + r + '" fill="none" stroke="#EFE8DD" stroke-width="3.5"/>' +
    (f ? '<circle cx="26" cy="26" r="' + r + '" fill="none" stroke="url(#gg)" stroke-width="3.5" stroke-linecap="round" stroke-dasharray="' +
      (c * f).toFixed(1) + ' ' + c.toFixed(1) + '"/>' : '') +
    '<defs><linearGradient id="gg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#C9A35E"/><stop offset="1" stop-color="#8A6430"/></linearGradient></defs></svg>' +
    '<div class="num">' + (w.score === '' ? '<small>—</small>' : '<span>' + w.score + '<small>/4</small></span>') + '</div></div>';
}
function card(w){
  var sub = [w.aGrape, w.aRegion, w.aCountry, w.aVintage].filter(Boolean);
  var title = w.producer ? esc(w.producer) : (w.aGrape ? esc(w.aGrape) : 'Not yet revealed');
  var color = SW[w.color] || '';
  var h = '<article class="wine"' + (color ? ' style="--wc:' + color + '"' : '') + '>' +
    '<header class="wh"><div class="meta"><div class="k eyebrow">' + esc(w.dateLabel || '') + (w.dateLabel ? ' · ' : '') + 'Wine #' + esc(w.wineNo) + '</div>' +
    '<h3' + (w.producer || w.aGrape ? '' : ' class="un"') + '>' + title + '</h3>' +
    (sub.length && w.producer ? '<div class="sub2">' + esc(sub.join(' · ')) + '</div>' :
      (!w.producer && !w.aGrape && w.gGrape ? '<div class="sub2"><i>My guess</i> ' + esc(w.gGrape) + '</div>' : '')) +
    '</div>' + ring(w) +
    (w.ymd ? '<button class="edit" type="button" title="Edit this wine" aria-label="Edit this wine" data-w="' + w.ymd + '|' + w.wineNo + '" data-l="' + esc(w.label) + '">' + PEN + '</button>' : '') +
    '</header><div class="wg">';
  // appearance & nose
  var an = [['Clarity','clarity'],['Intensity','appInt'],['Color','color'],['Condition','condition'],['Nose','noseInt'],['Development','development']]
    .filter(function(p){ return w[p[1]]; });
  h += '<section class="c c1"><h4 class="eyebrow">Appearance &amp; Nose</h4>' + (an.length ? '<dl class="dl">' + an.map(function(p){
      return '<dt>' + p[0] + '</dt><dd>' + (p[1] === 'color' && SW[w.color] ? '<span class="sw" style="background:' + SW[w.color] + '"></span>' : '') + esc(lg(w[p[1]])) + '</dd>';
    }).join('') + '</dl>' : '<p class="hint">Not recorded</p>') + '</section>';
  // structure
  h += '<section class="c c2"><h4 class="eyebrow">Structure</h4><div class="sts">' + [['Sweetness','sweetness',L.sweetness],['Acidity','acidity',L.five],
      ['Tannin','tannin',L.five],['Alcohol','alcohol',L.alcohol],['Body','body',L.body],['Flavor Int.','flavInt',L.intensity],['Finish','finish',L.finish]]
    .map(function(p){ var v = w[p[1]], i = v ? idx(p[2], v) : -1;
      return '<div class="st' + (v ? '' : ' na') + '"><span class="l">' + p[0] + '</span><span class="segs">' +
        p[2].map(function(_, j){ return '<i' + (j <= i ? ' class="f"' : '') + '></i>'; }).join('') + '</span><span class="v">' + (v ? esc(sh(v)) : '—') + '</span></div>';
    }).join('') + '</div></section>';
  // aromas & flavors
  var nts = [['Appearance','appNotes'],['Aromas','aromas'],['Nose Comments','noseNotes'],['Flavors','flavors'],['Tannin','tanNature'],['Palate','palate']].filter(function(p){ return w[p[1]]; });
  h += '<section class="c c3"><h4 class="eyebrow">Aromas &amp; Flavors</h4>' + (nts.length ? nts.map(function(p){
      return '<div class="nt"><span class="l">' + p[0] + '</span><p>' + esc(w[p[1]]) + '</p></div>'; }).join('') : '<p class="hint">Not recorded</p>') + '</section>';
  // quality & aging
  var bl = (w.blic || '').split(/\\s*,\\s*/);
  h += '<section class="c c4"><h4 class="eyebrow">Quality &amp; Aging</h4>' +
    '<div class="q"><span class="big">' + (w.quality ? esc(w.quality) : '<span class="hint">Not assessed</span>') + '</span></div>' +
    '<div class="tags">' + L.blic.map(function(b){ return '<span class="tag' + (bl.indexOf(b) >= 0 ? ' on' : '') + '">' + b + '</span>'; }).join('') + '</div>' +
    (w.qReason ? '<div class="nt"><span class="l">Reasoning</span><p>' + esc(w.qReason) + '</p></div>' : '') +
    '<div class="hr"></div><div class="ag"><span class="lab">Bottle Aging</span><span class="val">' + (w.aging ? esc(w.aging) : '—') + '</span></div>' +
    (w.aReason ? '<div class="nt" style="margin-top:8px"><p>' + esc(w.aReason) + '</p></div>' : '') + '</section>';
  // guess → actual
  if (w.open) {
    h += '<section class="c c5"><h4 class="eyebrow">The Wine · Tasted Open</h4><div class="gx one">' +
      [['Grape','aGrape'],['Country','aCountry'],['Region','aRegion'],['Vintage','aVintage']].map(function(p){
        return '<span class="gf">' + p[0] + '</span><span class="ga">' + (w[p[1]] ? esc(w[p[1]]) : '—') + '</span>'; }).join('') + '</div></section>';
    return h + '</div></article>';
  }
  h += '<section class="c c5"><h4 class="eyebrow">Guess → Actual</h4><div class="gx"><span></span><span class="gh">My Guess</span><span class="gh a">Actual</span>' +
    [['Grape','gGrape','aGrape'],['Country','gCountry','aCountry'],['Region','gRegion','aRegion'],['Vintage','gVintage','aVintage']].map(function(p, i){
      var hit = w.hits ? w.hits[i] : null, cls = hit === null || !w[p[1]] ? '' : hit ? ' ok' : ' no';
      return '<span class="gf">' + p[0] + '</span><span class="gg' + cls + '">' + (w[p[1]] ? esc(w[p[1]]) : '—') +
        (cls ? '<b class="mk">' + (hit ? '✓' : '✕') + '</b>' : '') + '</span><span class="ga">' + (w[p[2]] ? esc(w[p[2]]) : '—') + '</span>';
    }).join('') + '</div></section>';
  return h + '</div></article>';
}


/* ====================================================================== PRINT: measured, pre-paginated pages */
var PAGE_H = Math.floor(7.9 * 96) - 14;        // US Letter landscape minus .3in margins, small safety margin
var PER_PAGE_MAX = 3;
function pcard(w){
  var col = SW[w.color] || '';
  var sub = [w.aGrape, w.aRegion, w.aCountry, w.aVintage].filter(Boolean).join(' · ');
  var title = w.producer || w.aGrape || 'Not yet revealed';
  var h = '<div class="pc"' + (col ? ' style="--wc:' + col + '"' : '') + '><table class="pch"><tr><td>' +
    '<span class="k">' + esc(w.dateLabel || '') + (w.dateLabel ? ' · ' : '') + 'Wine #' + esc(w.wineNo) + '</span>' +
    '<span class="tt' + (w.producer || w.aGrape ? '' : ' un') + '">' + esc(title) + '</span>' +
    (w.producer && sub ? '<span class="sb">' + esc(sub) + '</span>' : '') +
    '</td><td class="sc">' + (w.open ? '<span>Tasted open</span>' : w.score === '' ? '' : '<span>Score ' + w.score + ' / 4</span>') + '</td></tr></table>';
  h += '<table class="pt"><colgroup><col style="width:15%"><col style="width:16.5%"><col style="width:26%"><col style="width:22%"><col style="width:20.5%"></colgroup><tbody><tr>';
  // appearance & nose
  var an = [['Clarity','clarity'],['Intensity','appInt'],['Color','color'],['Condition','condition'],['Nose','noseInt'],['Development','development']]
    .filter(function(p){ return w[p[1]]; });
  h += '<td><h4>Appearance &amp; Nose</h4>' + (an.length ? '<table class="kv">' + an.map(function(p){
      return '<tr><td class="l">' + p[0] + '</td><td class="v">' + (p[1] === 'color' && SW[w.color] ? '<span class="dot" style="background:' + SW[w.color] + '"></span>' : '') +
        esc(lg(w[p[1]])) + '</td></tr>'; }).join('') + '</table>' : '<span class="hint">Not recorded</span>') + '</td>';
  // structure
  h += '<td><h4>Structure</h4>' + [['Sweetness','sweetness',L.sweetness],['Acidity','acidity',L.five],['Tannin','tannin',L.five],
      ['Alcohol','alcohol',L.alcohol],['Body','body',L.body],['Flavor Int.','flavInt',L.intensity],['Finish','finish',L.finish]].map(function(p){
      var v = w[p[1]], i = v ? idx(p[2], v) : -1;
      return '<div class="ps' + (v ? '' : ' na') + '"><table><tr><td class="l">' + p[0] + '</td><td class="v">' + (v ? esc(sh(v)) : '—') + '</td></tr></table>' +
        '<table class="pbar"><tr>' + p[2].map(function(_, j){ return '<td' + (j <= i ? ' class="f"' : '') + '></td>'; }).join('') + '</tr></table></div>';
    }).join('') + '</td>';
  // aromas & flavors
  var nts = [['Appearance','appNotes'],['Aromas','aromas'],['Nose Comments','noseNotes'],['Flavors','flavors'],['Tannin','tanNature'],['Palate','palate']].filter(function(p){ return w[p[1]]; });
  h += '<td><h4>Aromas &amp; Flavors</h4>' + (nts.length ? nts.map(function(p){
      return '<div class="nt"><span class="l">' + p[0] + '</span><p>' + esc(w[p[1]]) + '</p></div>'; }).join('') : '<span class="hint">Not recorded</span>') + '</td>';
  // quality & aging
  var bl = (w.blic || '').split(/\\s*,\\s*/);
  h += '<td><h4>Quality &amp; Aging</h4><div class="big">' + (w.quality ? esc(w.quality) : '<span class="hint">Not assessed</span>') + '</div>' +
    '<div class="tags">' + L.blic.map(function(b){ return '<span class="tag' + (bl.indexOf(b) >= 0 ? ' on' : '') + '">' + b + '</span>'; }).join('') + '</div>' +
    (w.qReason ? '<div class="nt"><span class="l">Reasoning</span><p>' + esc(w.qReason) + '</p></div>' : '') +
    '<div class="hr"></div><table class="kv"><tr><td class="l">Bottle Aging</td><td class="v">' + (w.aging ? esc(w.aging) : '—') + '</td></tr></table>' +
    (w.aReason ? '<div class="nt" style="margin-top:2px"><p>' + esc(w.aReason) + '</p></div>' : '') + '</td>';
  // guess → actual
  if (w.open) {
    h += '<td><h4>The Wine · Tasted Open</h4><table class="gt"><colgroup><col style="width:30%"><col style="width:70%"></colgroup>' +
      [['Grape','aGrape'],['Country','aCountry'],['Region','aRegion'],['Vintage','aVintage']].map(function(p){
        return '<tr><td class="f">' + p[0] + '</td><td class="ac" style="border-radius:5px">' + (w[p[1]] ? esc(w[p[1]]) : '—') + '</td></tr>'; }).join('') + '</table></td>';
    return h + '</tr></tbody></table></div>';
  }
  h += '<td><h4>Guess → Actual</h4><table class="gt"><colgroup><col style="width:26%"><col style="width:37%"><col style="width:37%"></colgroup>' +
    '<tr><th></th><th>My Guess</th><th class="a">Actual</th></tr>' +
    [['Grape','gGrape','aGrape'],['Country','gCountry','aCountry'],['Region','gRegion','aRegion'],['Vintage','gVintage','aVintage']].map(function(p, i){
      var hit = w.hits ? w.hits[i] : null, cls = hit === null || !w[p[1]] ? '' : hit ? ' ok' : ' no';
      return '<tr><td class="f">' + p[0] + '</td><td class="g' + cls + '">' + (w[p[1]] ? esc(w[p[1]]) : '—') +
        (cls ? '<span class="mk">' + (hit ? '✓' : '✕') + '</span>' : '') + '</td><td class="ac">' + (w[p[2]] ? esc(w[p[2]]) : '—') + '</td></tr>';
    }).join('') + '</table></td>';
  return h + '</tr></tbody></table></div>';
}
function phead(meta){
  return '<table class="phd"><tr><td class="ttl">Blind Tasting Notes</td><td class="mt">' + esc(meta) + '</td></tr></table>';
}
function buildPrint(){
  var wines = applyFilterSort(ALL, SUM.field, SUM.value, SUM.sort, SUM.desc ? 'Descending' : 'Ascending');
  var filtered = SUM.field !== '(no filter)' && SUM.value !== '(all)';
  var stamp = new Date().toLocaleDateString('en-US', { month: 'numeric', day: 'numeric', year: '2-digit' });
  var meta = (filtered ? SUM.field + ': ' + SUM.value + ' · ' : '') + wines.length + ' wine' + (wines.length === 1 ? '' : 's') + ' · printed ' + stamp;
  // 1) measure every card at the exact printed width
  var m = $('printMeasure');
  m.innerHTML = phead(meta + ' · page 0 of 0') + wines.map(pcard).join('');
  var headH = m.firstChild.offsetHeight + 8;
  var cards = [].slice.call(m.querySelectorAll('.pc')).map(function(el){ return el.offsetHeight + 8; });
  var avail = PAGE_H - headH;
  // 2) pack whole cards onto pages (never split a wine); shrink a lone card only if it is taller than a page
  var pages = [], cur = null;
  wines.forEach(function(w, i){
    var hgt = cards[i];
    if (!cur || cur.items.length >= PER_PAGE_MAX || cur.h + hgt > avail) { cur = { items: [], h: 0 }; pages.push(cur); }
    cur.items.push({ w: w, h: hgt }); cur.h += hgt;
  });
  m.innerHTML = '';
  // 3) write the finished pages
  $('printRoot').innerHTML = pages.map(function(pg, p){
    return '<div class="ppage">' + phead(meta + ' · page ' + (p + 1) + ' of ' + pages.length) +
      pg.items.map(function(it){
        var html = pcard(it.w);
        return it.h > avail ? '<div style="zoom:' + (avail / it.h).toFixed(3) + '">' + html + '</div>' : html;
      }).join('') + '</div>';
  }).join('') || '<div class="ppage">' + phead(meta) + '<p class="hint">No wines to print.</p></div>';
  buildPrint.fresh = true;
  return pages.length;
}

/* ====================================================================== start */
function start(init){
  S = init.scales; URLS = init.urls; BOOT.today = init.today;
  if (URLS.sheet) $('sheetLink').href = URLS.sheet; else $('sheetLink').style.display = 'none';
  var saved = recall(SUM_KEY); if (saved) for (var k in SUM) if (saved[k] !== undefined) SUM[k] = saved[k];
  if (!FILTERS.some(function(f){ return f[0] === SUM.field; })) SUM.field = '(no filter)';
  if (!SORTS.some(function(s){ return s[0] === SUM.sort; })) SUM.sort = 'Date & Wine #';
  fillSummaryControls(); setData(init.all); syncControls();
  var draft = recall(DRAFT_KEY), d = today();
  if (BOOT.d && BOOT.n) {
    if (draft && !(draft.orig && draft.orig.date === BOOT.d && +draft.orig.wineNo === +BOOT.n)) {
      show(draft.rec, draft.orig, true);
      ask('You have an unsaved draft (' + label() + '). Open the wine you chose instead?', 'Open that wine', 'Keep my draft')
        .then(function(go){ if (go) openWine(BOOT.d, +BOOT.n); });
    } else if (draft) { show(draft.rec, draft.orig, true); toast('Restored your unsaved changes'); }
    else openWine(BOOT.d, +BOOT.n);
  } else if (draft) { show(draft.rec, draft.orig, true); toast('Restored your unsaved draft'); }
  else show({ date: d, wineNo: nextNo(d) }, null, false);
  setView(BOOT.view === 'summary' && !(BOOT.d && BOOT.n) ? 'summary' : 'entry');
}
api('appInit').then(start).catch(function(err){
  var m = '<div class="loading">Could not open your tasting log. ' + esc(err && err.message || err) + '</div>';
  $('entryMain').innerHTML = m; $('wines').innerHTML = m;
  if (isAuth(err)) signInExpired();
});
</script>
</body>
</html>
`;

if (typeof module !== 'undefined') module.exports = { blockHeights, textLines, normalize, applyFilterSort, filterOptions, blockCells, SEED, QS, FILTERS, SORTS, BLOCK, NC };
