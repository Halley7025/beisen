export function clean(text) {
  return text.normalize('NFKC').toLowerCase().replace(/[^\p{L}\p{N}.%+-]/gu, '');
}

function pairs(text) {
  return new Set(Array.from({length: Math.max(0, text.length - 1)}, (_, i) => text.slice(i, i + 2)));
}

export function buildIndex(questions) {
  return questions.map(q => ({
    q, tokens: pairs(clean([q.stem, ...Object.values(q.options || {})].join(' ')))
  }));
}

export function findMatches(index, query) {
  const text = clean(query);
  if (text.length < 4) return [];
  const tokens = pairs(text);
  return index.map(({q, tokens: known}) => {
    let hits = 0;
    for (const token of tokens) if (known.has(token)) hits++;
    return {q, score: hits / tokens.size};
  }).filter(row => row.score >= 0.56).sort((a,b) => b.score - a.score).slice(0, 3);
}

export function photoLetter(query, answer) {
  if (!answer) return '';
  const blocks = [...query.normalize('NFKC').matchAll(/^\s*([A-E])[.、:)\s]+([\s\S]*?)(?=^\s*[A-E][.、:)\s]+|(?![\s\S]))/gmi)];
  const matches = blocks.filter(match => clean(match[2]) === clean(answer));
  return matches.length === 1 ? matches[0][1].toUpperCase() : '';
}
