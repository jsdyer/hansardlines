export function words(text) {
  return (text.toLowerCase().replaceAll("’", "'").match(/[\p{L}\p{N}]+(?:'[\p{L}\p{N}]+)*/gu) || []);
}

export function mentions(tokens, phrase) {
  if (!phrase.length) return 0;
  let total = 0;
  for (let i = 0; i <= tokens.length - phrase.length; i++) {
    if (tokens[i] === phrase[0] && phrase.every((w, j) => w === tokens[i + j])) total++;
  }
  return total;
}

export function prepare(sittings) {
  return sittings.map(day => ({...day, turns: day.turns.map(turn => ({...turn,
    tokens: turn.paragraphs.map(words)
  }))}));
}

export function search(sittings, query, filters = {}) {
  const phrase = words(query);
  const days = [], matches = [];
  let wordCount = 0, count = 0;
  for (const day of sittings) {
    if (filters.sitting && String(day.number) !== filters.sitting) continue;
    let totalWords = 0, hits = 0;
    for (const turn of day.turns) {
      if ((filters.party && filters.party !== turn.party) || (filters.speaker && filters.speaker !== turn.speaker)) continue;
      let turnHits = 0, sample;
      for (const [i, tokens] of turn.tokens.entries()) {
        const n = mentions(tokens, phrase);
        totalWords += tokens.length;
        if (n && !sample) sample = turn.paragraphs[i];
        turnHits += n;
      }
      if (turnHits) matches.push({date:day.date, speaker:turn.speaker, party:turn.party, hits:turnHits, sample, url:day.url+"#Int-"+turn.id});
      hits += turnHits;
    }
    days.push({date:day.date, number:day.number, words:totalWords, hits});
    wordCount += totalWords;
    count += hits;
  }
  return {days, matches, count, words:wordCount};
}

export function rate(n, total) {
  return total ? (n * 10000 / total).toFixed(2) : "—";
}

// Show the actual phrase even when a member speaks in long paragraphs.
export function excerpt(paragraph, query) {
  const needle = words(query);
  const offsets = Array.from(paragraph.matchAll(/[\p{L}\p{N}]+(?:[’'][\p{L}\p{N}]+)*/gu));
  const normalized = offsets.map(m => m[0].toLowerCase().replaceAll("’","'"));
  const i = normalized.findIndex((w,k) => w === needle[0] && needle.every((x,j) => normalized[k+j] === x));
  if (i < 0) return paragraph;
  const first = Math.max(0,i-12), last = Math.min(offsets.length-1,i+needle.length+14);
  const end = offsets[last].index + offsets[last][0].length;
  return (first ? "…" : "") + paragraph.slice(offsets[first].index,end) + (last < offsets.length-1 ? "…" : "");
}
