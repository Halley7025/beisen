// Compare foreground density on a 24 × 24 grid after removing blank margins.
export function signature(data, width, height) {
  let lo = 255, hi = 0;
  for (const v of data) {
    lo = Math.min(lo, v);
    hi = Math.max(hi, v);
  }
  if (hi - lo < 12) return null;
  const threshold = hi - (hi - lo) * .25;
  let left = width, right = -1, top = height, bottom = -1;
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      if (data[y * width + x] >= threshold) continue;
      left = Math.min(left, x);
      right = Math.max(right, x);
      top = Math.min(top, y);
      bottom = Math.max(bottom, y);
    }
  }
  if (right <= left || bottom <= top) return null;
  const w = right - left + 1, h = bottom - top + 1;
  const bins = new Float32Array(576);
  for (let i = 0; i < bins.length; i++) {
    const col = i % 24, row = Math.floor(i / 24);
    const x0 = Math.min(w-1, Math.round(col*w/24)), y0 = Math.min(h-1, Math.round(row*h/24));
    const x1 = Math.max(x0+1, Math.round((col+1)*w/24)), y1 = Math.max(y0+1, Math.round((row+1)*h/24));
    let ink = 0;
    for (let y = y0; y < y1; y++) {
      for (let x = x0; x < x1; x++) if (data[(y+top)*width+x+left] < threshold) ink++;
    }
    bins[i] = 255 * ink / ((x1-x0)*(y1-y0));
  }
  return {bins, aspect:w/h};
}

export function rankImages(sample, records) {
  if (!sample) return [];
  return records.map(([file, ids, aspect, encoded]) => {
    const ref = atob(encoded);
    let dot = 0, norm = 0, refNorm = 0;
    for (let i = 0; i < ref.length; i++) {
      const a = sample.bins[i], b = ref.charCodeAt(i);
      dot += a*b;
      norm += a*a;
      refNorm += b*b;
    }
    const score = dot / (Math.sqrt(norm*refNorm) || 1) *
      Math.exp(-0.45 * Math.abs(Math.log(sample.aspect/aspect)));
    return {file, ids, score};
  }).filter(row => row.score >= .67).sort((a,b) => b.score-a.score).slice(0,3);
}
