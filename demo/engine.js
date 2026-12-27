// Search over the articles of a law: BM25 on Arabic word stems, widened with a lexicon that
// maps everyday words ("راتب", "فصلوني") to the words the law uses ("أجر", "فسخ العقد").
const PREFIXES = ['وال', 'بال', 'كال', 'فال', 'ال', 'لل'];
const SUFFIXES = ['ها', 'ان', 'ات', 'ون', 'ين', 'يه', 'ه', 'ي'];
const FOLD = { أ: 'ا', إ: 'ا', آ: 'ا', ٱ: 'ا', ى: 'ي', ة: 'ه', ؤ: 'و', ئ: 'ي' };
const STOP = new Set(('في من الي على علي عن ان او ما هو هي هذا هذه ذلك تلك التي الذي الذين كل قد لا لم لن ثم اذا بين '
  + 'مع كان كانت يكون تكون هل متي كيف ماذا اي ايه وفق خلال عند بعد قبل كم وش ايش ليش لي لو انا انه اقدر يقدر يقدرون ابغي ابغا تبغي يحق حق لازم ممكن '
  + 'لسا وانا فيها منها عليه عليها ماهي ماهو ياخذ اخذ يصير اسوي '
  + 'the a an of to in on for and or is are was be by with what which who when how does do i my me can if many much get it').split(' '));
export const normalize = (text) => text
  .replace(/\u064B\u0627|\u0627\u064B/g, '').replace(/[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]/g, '')
  .replace(/[أإآٱىةؤئ]/g, (c) => FOLD[c]).replace(/[٠-٩]/g, (d) => d.charCodeAt(0) - 0x0660).toLowerCase();
export function stem(token) {
  if (!/[\u0621-\u064A]/.test(token)) return token.length > 4 ? token.replace(/(ing|ed|s)$/, '') : token;
  if (token.startsWith('و') && token.length >= 4) token = token.slice(1);
  const prefix = PREFIXES.find((p) => token.startsWith(p) && token.length - p.length >= 2);
  if (prefix) token = token.slice(prefix.length);
  for (const s of SUFFIXES) if (token.endsWith(s) && token.length - s.length >= 2) token = token.slice(0, -s.length);
  return token;
}
const words = (text) => normalize(text).match(/[\p{L}\p{N}]+/gu) || [];
export const terms = (text) => words(text).filter((w) => !STOP.has(w)).map(stem);

// Parts of the law about particular groups, and the words that show a question is about them.
const GROUPS = [
  [/البحري/, 'بحار بحاره بحري سفينه ربان'], [/المناجم/, 'منجم مناجم محجر'], [/الأحداث/, 'حدث احداث طفل اطفال عمر قاصر child age'],
  [/تفتيش/, 'مفتش تفتيش مفتشين'],
  [/النساء/, 'حامل حمل ولاده الولاده وضع امومه رضاعه ارضع زوجي عده ارمله حضانه اطفال روضه امراه عامله موظفه نساء pregnant pregnancy maternity breastfeeding husband nursery daycare women woman'],
].map(([part, list]) => [part, new Set(list.split(' ').map((w) => stem(normalize(w))))]);

export function createSearch(articles, lexicon, { k1 = 1.6, b = 0.5, widen = 0.7, topic = 2, niche = 0.6, minimum = 4.5, familiar = 0.34 } = {}) {
  const docs = articles.map((a) => {
    const list = a.cancelled ? [] : [...terms(a.lines.join(' ')), ...Array(topic).fill(terms(a.topic || '')).flat()];
    const counts = new Map();
    for (const t of list) counts.set(t, (counts.get(t) || 0) + 1);
    return { counts, length: list.length };
  });
  const live = docs.filter((d) => d.length);
  const average = live.reduce((s, d) => s + d.length, 0) / live.length;
  const df = new Map();
  for (const d of live) for (const t of d.counts.keys()) df.set(t, (df.get(t) || 0) + 1);
  const idf = (t) => Math.log(1 + (live.length - (df.get(t) || 0) + 0.5) / ((df.get(t) || 0) + 0.5));
  const entries = lexicon.map(({ say, law }) => ({ say: say.map((s) => words(s).map(stem)), law: [...new Set(law.flatMap(terms))] }));

  // Words to look for, with a weight: 1 for the person's own words, less for words added by the lexicon.
  function expand(question) {
    const sequence = words(question).map(stem);
    const weights = new Map(terms(question).map((t) => [t, 1]));
    const added = [];
    const known = new Set([...weights.keys()].filter((t) => df.has(t)));
    for (const { say, law } of entries) {
      let size = 0;
      for (const phrase of say) for (let i = 0; i + phrase.length <= sequence.length; i += 1) {
        if (!phrase.every((p, j) => p === sequence[i + j])) continue;
        size = Math.max(size, phrase.length);
        phrase.forEach((p) => known.add(p));
      }
      if (!size) continue;
      const weight = widen * (size > 1 ? 1.5 : 1);
      for (const t of law) if ((weights.get(t) || 0) < weight) { weights.set(t, weight); added.push(t); }
    }
    const own = [...new Set(terms(question))];
    const share = own.length ? own.filter((t) => known.has(t)).length / own.length : 0;
    return { weights, added, share };
  }
  function search(question, limit = 5) {
    const { weights, added, share } = expand(question);
    const own = terms(question);
    const hits = docs.map((d, index) => {
      let score = 0;
      for (const [t, weight] of weights) {
        const tf = d.counts.get(t);
        if (tf) score += weight * idf(t) * tf * (k1 + 1) / (tf + k1 * (1 - b + b * d.length / average));
      }
      // Rules for sailors, miners, minors and women come first only when the question is about them.
      const special = GROUPS.some(([part, list]) => part.test(articles[index].part) && !own.some((t) => list.has(t)));
      return { index, score: special ? score * niche : score };
    }).filter((h) => h.score > 0).sort((x, y) => y.score - x.score || x.index - y.index).slice(0, limit);
    // Say "not found" when the match is weak or most of the question is about something else.
    const found = hits.length && hits[0].score >= minimum && share >= familiar;
    return { hits: found ? hits : [], best: hits[0]?.score || 0, share, weights, added };
  }
  // The lines of an article to highlight. The main rule comes first in most articles, so a later
  // line is chosen only when it matches the question clearly better.
  function pick(index, weights) {
    const lines = articles[index].lines;
    const scores = lines.map((line) => {
      const list = terms(line);
      const set = new Set(list);
      let score = 0;
      for (const [t, weight] of weights) if (set.has(t)) score += (weight === 1 ? 2 : weight) * idf(t); // the person's own words count most
      return score / Math.sqrt(12 + list.length);
    });
    let best = 0;
    scores.forEach((score, i) => { if (score > scores[best] * 1.35 + 0.05) best = i; });
    return [best];
  }
  return { search, pick, expand };
}
