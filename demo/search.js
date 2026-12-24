// The search step of the assistant, as in backend/app/core/text/arabic.py and retrieval/bm25.py.
const PREFIXES = ['وال', 'بال', 'كال', 'فال', 'ال', 'لل'];
const SUFFIXES = ['ها', 'ان', 'ات', 'ون', 'ين', 'يه', 'ه', 'ي'];
const FOLD = { أ: 'ا', إ: 'ا', آ: 'ا', ٱ: 'ا', ى: 'ي', ة: 'ه', ؤ: 'و', ئ: 'ي' };
const DIACRITICS = /[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]/g;
const TANWEEN_ALEF = /\u064B\u0627|\u0627\u064B/g; // the ending of "تأمينًا"
const WORD = /[\p{L}\p{N}]+/gu;
const STOPWORDS = new Set((
  'في من الي على علي عن ان او ما هو هي هذا هذه ذلك تلك التي الذي الذين كل قد لا لم لن ثم اذا بين '
  + 'مع كان كانت يكون تكون هل متي كيف ماذا اي ايه وفق خلال عند بعد قبل '
  + 'the a an of to in on for and or is are was be by with what which who when how does do'
).split(' '));

export const normalize = (text) => text
  .replace(TANWEEN_ALEF, '')
  .replace(DIACRITICS, '')
  .replace(/[أإآٱىةؤئ]/g, (letter) => FOLD[letter])
  .replace(/[٠-٩]/g, (digit) => digit.charCodeAt(0) - 0x0660)
  .replace(/[۰-۹]/g, (digit) => digit.charCodeAt(0) - 0x06F0)
  .toLowerCase();

export function lightStem(token) {
  if (!/[\u0621-\u064A]/.test(token)) return token;
  if (token.startsWith('و') && token.length >= 4) token = token.slice(1);
  const prefix = PREFIXES.find((p) => token.startsWith(p) && token.length - p.length >= 2);
  if (prefix) token = token.slice(prefix.length);
  for (const suffix of SUFFIXES) {
    if (token.endsWith(suffix) && token.length - suffix.length >= 2) token = token.slice(0, -suffix.length);
  }
  return token;
}

export const arabicAware = (text) =>
  (normalize(text).match(WORD) || []).filter((token) => !STOPWORDS.has(token)).map(lightStem);
export const splitOnSpaces = (text) => text.split(/\s+/).filter(Boolean);

// BM25 ranking. Returns [{ index, score }] for the passages that share a term with the question.
export function search(passages, question, tokenize, limit = 3, k1 = 1.5, b = 0.75) {
  const documents = passages.map(tokenize);
  const average = documents.reduce((sum, d) => sum + d.length, 0) / documents.length || 1;
  const scores = new Map();
  for (const term of new Set(tokenize(question))) {
    const counts = documents.map((d) => d.filter((token) => token === term).length);
    const containing = counts.filter(Boolean).length;
    const idf = Math.log(1 + (documents.length - containing + 0.5) / (containing + 0.5));
    counts.forEach((count, i) => {
      if (!count) return;
      const norm = k1 * (1 - b + (b * documents[i].length) / average);
      scores.set(i, (scores.get(i) || 0) + (idf * count * (k1 + 1)) / (count + norm));
    });
  }
  return [...scores].map(([index, score]) => ({ index, score }))
    .sort((x, y) => y.score - x.score || x.index - y.index).slice(0, limit);
}

// Split a document into articles ("المادة الأولى:", "Article 3:"), or into paragraphs when it has none.
export function split(text) {
  const heading = /^[ \t]*((?:ال)?مادة[ \t]+(?:\(?[0-9٠-٩]+\)?|ال[^\n:.،]{2,60})|Article[ \t]+\(?\d+\)?)[ \t]*(?=[:.\-–\n]|$)/gim;
  const starts = [...text.matchAll(heading)];
  if (!starts.length) return text.split(/\n\s*\n/).map((p) => p.trim()).filter(Boolean).map((p) => ({ title: '', text: p }));
  return starts.map((match, i) => {
    const body = text.slice(match.index + match[0].length, starts[i + 1]?.index).replace(/^[\s:.\-–]+/, '').trim();
    return { title: match[1].trim(), text: body };
  });
}
