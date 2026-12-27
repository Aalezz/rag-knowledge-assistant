// End-of-service award under articles 84, 85, 87 and 80 of the Saudi Labor Law.
export function award({ wage, years, months = 0, reason }) {
  const service = years + months / 12;
  const first = Math.min(service, 5) * wage / 2; // half a month's wage for each of the first five years
  const later = Math.max(service - 5, 0) * wage; // a month's wage for each year after that
  const full = first + later;
  let share = 1;
  let article = '84';
  if (reason === 'resign') {
    article = '85';
    share = service < 2 ? 0 : service <= 5 ? 1 / 3 : service < 10 ? 2 / 3 : 1;
  } else if (reason === 'special') article = '87';
  else if (reason === 'article80') { article = '80'; share = 0; }
  return { service, first, later, full, share, article, total: full * share };
}
