// Measure how often the right article is found.   node demo/eval/run.mjs [--min 0.9]
import { readFileSync } from 'node:fs';
import { createSearch } from '../engine.js';

const read = (name) => JSON.parse(readFileSync(new URL(name, import.meta.url)));
const law = read('../law.json'), questions = read('questions.json');
const ordinary = createSearch(law.map((a) => ({ ...a, topic: '' })), [], { niche: 1, minimum: 0, familiar: 0 });
const assistant = createSearch(law, read('../lexicon.json'));
function measure(engine, set) {
  const ranks = set.map(({ q, articles }) => engine.search(q, 5).hits.findIndex((h) => articles.includes(law[h.index].n.replace(' مكرر', 'm'))));
  const share = (k) => ranks.filter((r) => r >= 0 && r < k).length / set.length;
  return { first: share(1), top3: share(3), top5: share(5) };
}
const inScope = questions.filter((x) => x.articles.length);
const show = (r) => Object.entries(r).map(([k, v]) => `${k} ${(100 * v).toFixed(0)}%`).join('  ');
for (const name of new Set(inScope.map((x) => x.set))) {
  const set = inScope.filter((x) => x.set === name);
  console.log(`${name} (${set.length})\n  ordinary search  ${show(measure(ordinary, set))}\n  assistant        ${show(measure(assistant, set))}`);
}
const test = inScope.filter((x) => x.set !== 'development');
const result = measure(assistant, test);
const outside = questions.filter((x) => !x.articles.length);
console.log(`all test questions (${test.length})\n  assistant        ${show(result)}\noutside the law, refused: ${outside.filter((x) => !assistant.search(x.q).hits.length).length} of ${outside.length}`);
const minimum = Number(process.argv[process.argv.indexOf('--min') + 1]) || 0;
if (result.first < minimum) { console.error(`below the required ${minimum}`); process.exit(1); }
