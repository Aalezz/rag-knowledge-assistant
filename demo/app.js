import { createSearch } from './engine.js';
import { award } from './eos.js';

const OFFICIAL = 'https://www.hrsd.gov.sa/knowledge-centre/decisions-and-regulations/regulation-and-procedures/%D9%86%D8%B8%D8%A7%D9%85-%D8%A7%D9%84%D8%B9%D9%85%D9%84';
const TEXT = {
  ar: {
    page: 'مساعد نظام العمل السعودي', other: 'English', name: 'مساعد نظام العمل', navCalc: 'حاسبة نهاية الخدمة', navCode: 'الكود',
    title: 'اسأل عن حقوقك في العمل، وشوف المادة اللي تجاوبك', lead: 'اكتب سؤالك بكلامك العادي. الجواب من نص نظام العمل السعودي نفسه، ومعه رقم المادة.',
    placeholder: 'مثال: كم يوم إجازة الزواج؟', ask: 'اسأل',
    chips: ['كم إجازتي السنوية؟', 'كيف ينحسب الأوفرتايم؟', 'فصلوني بدون سبب', 'الشركة متأخرة في الراتب', 'كم أقصى فترة تجربة؟', 'كم إجازة الأمومة؟', 'قدمت استقالتي وما ردوا علي'],
    asked: 'سؤالك:', article: (n) => `المادة ${n}`, all: 'اعرض المادة كاملة', less: 'اعرض الأهم فقط', copy: 'انسخ مع رقم المادة', copied: 'تم النسخ', official: 'النص في موقع الوزارة',
    more: 'مواد ثانية ممكن تفيدك', lawName: 'نظام العمل السعودي',
    noneTitle: 'ما لقيت مادة تجاوب سؤالك', none: 'أنا أجاوب من نظام العمل فقط، وما أخمّن. جرّب تكتب السؤال بكلمات ثانية، مثل: إجازة، راتب، استقالة، فصل.',
    failed: 'ما قدرت أحمّل نص النظام. حدّث الصفحة وجرّب مرة ثانية.',
    proofTitle: 'كيف يلقى المادة الصحيحة؟',
    proof1: 'الناس يقولون "راتب" و"فصلوني" و"أوفرتايم"، والنظام يقول "أجر" و"فسخ العقد" و"ساعات عمل إضافية". المساعد يترجم كلامك لكلام النظام، ويفهم الكلمة العربية مهما تغيّر شكلها، ثم يرتّب مواد النظام حسب قربها من سؤالك.',
    proof2: 'ما يكتب جوابًا من عنده. يعرض نص المادة كما هو، وإذا كان السؤال خارج النظام يقول لك.',
    plain: 'بحث عربي عادي', ours: 'هذا المساعد', proofNote: 'نسبة الأسئلة اللي طلعت مادتها الصحيحة أول نتيجة، من 77 سؤالًا ما استُخدمت في التطوير، و36 منها مبنية على أدلة وزارتي العدل والموارد البشرية. قيست قبل آخر التحسينات. الأسئلة كُتبت للاختبار وليست من مستخدمين فعليين.',
    calcTitle: 'احسب مكافأة نهاية الخدمة', calcSub: 'حسب المواد 80 و84 و85 و87 من النظام.', wage: 'آخر أجر شهري (ريال)', years: 'سنوات الخدمة', months: 'وأشهر', reason: 'سبب انتهاء العمل',
    reasons: { ended: 'انتهاء العقد أو إنهاؤه من صاحب العمل', resign: 'استقالة', special: 'زواج العاملة خلال 6 أشهر، أو الولادة خلال 3 أشهر، أو قوة قاهرة', article80: 'فصل بموجب المادة 80' },
    calcNote: 'المبلغ تقديري. النظام يحسب المدد بالتقويم الهجري ما لم ينص العقد على غيره، والأجر يشمل البدلات الثابتة إلا ما اتُّفق على استثنائه.',
    total: 'المكافأة المستحقة', sar: 'ريال', first: 'أول خمس سنوات (نصف شهر عن كل سنة)', later: 'ما بعدها (شهر عن كل سنة)', share: 'النسبة المستحقة', shares: { 0: 'لا شيء', 0.33: 'الثلث', 0.67: 'الثلثان', 1: 'كاملة' }, read: (n) => `اقرأ المادة ${n}`, invalid: 'أدخل الأجر ومدة الخدمة.',
    disclaimer: 'مشروع شخصي غير تابع لأي جهة حكومية. أداة للمعرفة فقط، وليست استشارة قانونية. للحالات المهمة راجع الوزارة أو محاميًا.', source: 'النص من موقع وزارة الموارد البشرية، نسخة ديسمبر 2026:', sourceLink: 'نظام العمل', by: 'تصميم وتطوير',
  },
  en: {
    page: 'Saudi Labor Law Assistant', other: 'العربية', name: 'Saudi Labor Law Assistant', navCalc: 'End-of-service calculator', navCode: 'Code',
    title: 'Ask about your rights at work and see the article that answers', lead: 'Ask in everyday Arabic or simple English. The answer is the text of the Saudi Labor Law itself, in Arabic, with its article number.',
    placeholder: 'Example: how is overtime paid?', ask: 'Ask',
    chips: ['How is overtime paid?', 'Can I be fired while pregnant?', 'Sick leave pay', 'Notice period', 'How long is probation?', 'كم يوم إجازة الزواج؟'],
    asked: 'You asked:', article: (n) => `Article ${n.replace('مكرر', 'bis')}`, all: 'Show the whole article', less: 'Show the key part only', copy: 'Copy with article number', copied: 'Copied', official: 'Text on the ministry site',
    more: 'Other articles that may help', lawName: 'نظام العمل السعودي',
    noneTitle: 'No article answers that', none: 'I answer from the Labor Law only, and I don\'t guess. Try other words, such as leave, salary, resignation or dismissal.',
    failed: 'The law could not be loaded. Reload the page and try again.',
    proofTitle: 'How does it find the right article?',
    proof1: 'People say "salary", "they fired me" and "overtime" in everyday Arabic, while the law uses formal terms. The assistant translates your words into the law\'s words, recognises Arabic words in all their forms, and ranks the articles by how well they fit your question.',
    proof2: 'It writes no answer of its own. It shows the article as published, and tells you when a question is outside the law.',
    plain: 'Ordinary Arabic search', ours: 'This assistant', proofNote: 'Share of questions whose correct article came first, on 77 questions not used in development. 36 of them are based on guides from the Ministry of Justice and the Ministry of Human Resources. Measured before the latest improvements. The questions were written for testing and do not come from real users.',
    calcTitle: 'Calculate the end-of-service award', calcSub: 'Based on articles 80, 84, 85 and 87.', wage: 'Last monthly wage (SAR)', years: 'Years of service', months: 'and months', reason: 'Why the job ended',
    reasons: { ended: 'Contract ended, or the employer ended it', resign: 'Resignation', special: 'Woman within 6 months of marriage or 3 of childbirth, or force majeure', article80: 'Dismissal under article 80' },
    calcNote: 'An estimate. The law counts periods in the Hijri calendar unless the contract says otherwise, and the wage includes fixed allowances unless some were excluded by agreement.',
    total: 'Award due', sar: 'SAR', first: 'First five years (half a month each)', later: 'Later years (one month each)', share: 'Share due', shares: { 0: 'None', 0.33: 'One third', 0.67: 'Two thirds', 1: 'Full' }, read: (n) => `Read article ${n}`, invalid: 'Enter the wage and length of service.',
    disclaimer: 'A personal project, not affiliated with any government body. For information only, not legal advice. For important cases, contact the ministry or a lawyer.', source: 'Text from the Ministry of Human Resources website, December 2026 version:', sourceLink: 'Saudi Labor Law (Arabic)', by: 'Designed and built by',
  },
};
const $ = (id) => document.getElementById(id);
const el = (tag, props = {}, ...children) => { const node = Object.assign(document.createElement(tag), props); node.append(...children); return node; };
const money = (n) => Math.round(n).toLocaleString('en-US');
let lang = 'ar';
let law, engine, view = null; // view: what the answer card shows, so it can be redrawn in the other language

function articleCard(index, question, lines, others) {
  const t = TEXT[lang];
  const a = law[index];
  const body = el('div', { className: 'text', lang: 'ar', dir: 'rtl' }, ...a.lines.map((line, i) =>
    el('p', { className: lines.includes(i) ? 'hit' : 'rest', textContent: line })));
  // A long article is shortened to the highlighted line, unless that line introduces a list.
  const long = a.lines.length > lines.length && a.lines.join(' ').length > 700 && !/:\s*$/.test(a.lines[lines[0]]);
  const acts = el('div', { className: 'acts' });
  if (long) {
    body.classList.add('cut');
    const toggle = el('button', { type: 'button', textContent: t.all, onclick: () => { toggle.textContent = body.classList.toggle('cut') ? t.all : t.less; } });
    acts.append(toggle);
  }
  const copy = el('button', { type: 'button', textContent: t.copy, onclick: async () => {
    const text = `${lines.map((i) => a.lines[i]).join('\n')}\n(${a.title}، ${t.lawName})`;
    try { await navigator.clipboard.writeText(text); copy.textContent = t.copied; setTimeout(() => { copy.textContent = t.copy; }, 1800); } catch { /* the browser blocked the clipboard */ }
  } });
  acts.append(copy, el('a', { href: OFFICIAL, target: '_blank', rel: 'noopener', textContent: t.official }));
  const parts = [];
  if (question) parts.push(el('p', { className: 'asked' }, `${t.asked} `, el('bdi', { textContent: question })));
  parts.push(el('p', { className: 'where', textContent: t.article(a.n) }), el('h2', { lang: 'ar', dir: 'rtl', textContent: a.topic }), body, acts);
  if (others.length) {
    parts.push(el('div', { className: 'more' }, el('h3', { textContent: t.more }), el('ul', {}, ...others.map((i) =>
      el('li', {}, el('button', { type: 'button', onclick: () => { view = { question, index: i, lines: engine.pick(i, question ? engine.expand(question).weights : new Map()), others: [index, ...others].filter((o) => o !== i) }; draw(true); } },
        el('span', { lang: 'ar', dir: 'rtl', textContent: law[i].topic }), el('small', { textContent: t.article(law[i].n) })))))));
  }
  return parts;
}
function draw(focus) {
  const t = TEXT[lang];
  if (!view) return;
  $('answer').replaceChildren(...(view.none
    ? [el('p', { className: 'asked' }, `${t.asked} `, el('bdi', { textContent: view.question })), el('h2', { textContent: t.noneTitle }), el('p', { textContent: t.none, style: 'margin-top:8px' })]
    : articleCard(view.index, view.question, view.lines, view.others)));
  if (focus) { $('answer').focus({ preventScroll: true }); $('answer').scrollIntoView({ block: 'start' }); }
}
function ask(question, focus = true) {
  const text = question.trim();
  if (!text || !engine) return;
  $('q').value = text;
  const { hits, weights } = engine.search(text, 4);
  view = hits.length
    ? { question: text, index: hits[0].index, lines: engine.pick(hits[0].index, weights), others: hits.slice(1).filter((h) => h.score > hits[0].score * 0.35).map((h) => h.index) }
    : { question: text, none: true };
  draw(focus);
}
function openArticle(n) {
  const index = law.findIndex((a) => a.n === n);
  view = { question: '', index, lines: [0], others: [] };
  draw(true);
}
function calculate() {
  const t = TEXT[lang];
  const f = $('eos').elements;
  const wage = f.wage.valueAsNumber, years = f.years.valueAsNumber, months = f.months.valueAsNumber || 0;
  if (!(wage >= 0) || !(years >= 0) || f.months.validity.rangeOverflow || months < 0) { $('result').replaceChildren(el('p', { textContent: t.invalid })); return; }
  const r = award({ wage, years, months, reason: f.reason.value });
  const row = (name, value) => el('div', {}, el('dt', { textContent: name }), el('dd', { textContent: value }));
  $('result').replaceChildren(
    el('p', { textContent: t.total }), el('p', { className: 'total' }, `${money(r.total)} `, el('small', { textContent: t.sar })),
    el('dl', {}, row(t.first, money(r.first)), row(t.later, money(r.later)), row(t.share, t.shares[Math.round(r.share * 100) / 100])),
    el('button', { type: 'button', textContent: t.read(r.article), onclick: () => openArticle(r.article) }));
}
function setLanguage(next) {
  lang = next;
  const t = TEXT[lang];
  Object.assign(document.documentElement, { lang, dir: lang === 'ar' ? 'rtl' : 'ltr' });
  document.title = t.page;
  for (const node of document.querySelectorAll('[data-t]')) node.textContent = t[node.dataset.t];
  $('lang').textContent = t.other;
  $('lang').lang = lang === 'ar' ? 'en' : 'ar';
  $('q').placeholder = t.placeholder;
  $('q').setAttribute('aria-label', t.placeholder);
  $('chips').replaceChildren(...t.chips.map((c) => el('button', { type: 'button', textContent: c, onclick: () => ask(c) })));
  for (const option of $('eos').elements.reason.options) option.textContent = t.reasons[option.value];
  calculate();
  draw(false);
}
$('ask').addEventListener('submit', (event) => { event.preventDefault(); ask($('q').value); });
$('eos').addEventListener('input', calculate);
$('eos').addEventListener('submit', (event) => event.preventDefault());
$('lang').addEventListener('click', () => {
  setLanguage(lang === 'ar' ? 'en' : 'ar');
  if (!edited) { ask(TEXT[lang].chips[0], false); $('q').value = ''; }
});
let edited = false;
$('q').addEventListener('input', () => { edited = true; });
$('chips').addEventListener('click', () => { edited = true; });
setLanguage('ar');
try {
  const [articles, lexicon] = await Promise.all(['law.json', 'lexicon.json'].map((file) => fetch(file).then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); })));
  law = articles;
  engine = createSearch(law, lexicon);
  ask(TEXT.ar.chips[0], false);
  $('q').value = '';
} catch (error) {
  console.error(error);
  $('answer').replaceChildren(el('p', { textContent: TEXT[lang].failed }));
}
