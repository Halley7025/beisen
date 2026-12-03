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

// A whole-question photo often has a heading, diagram and options separated
// by blank rows. Compare plausible contiguous bands as well as the full crop.
export function photoSamples(gray, width, height) {
  const corrected = new Uint8ClampedArray(gray.length);
  const tile = 32;
  for (let y = 0; y < height; y += tile) {
    for (let x = 0; x < width; x += tile) {
      const endX = Math.min(width,x+tile), endY = Math.min(height,y+tile);
      let white = 0;
      for (let row=y; row<endY; row++) {
        for (let col=x; col<endX; col++) white = Math.max(white,gray[row*width+col]);
      }
      for (let row=y; row<endY; row++) {
        for (let col=x; col<endX; col++) {
          const i=row*width+col;
          corrected[i] = white < 60 ? gray[i] : 255*gray[i]/white;
        }
      }
    }
  }
  const bands = [];
  let first = -1, last = -1;
  const gap = Math.max(3, Math.round(height*.012));
  for (let y=0; y<height; y++) {
    let ink = 0;
    for (let x=0; x<width; x++) if (corrected[y*width+x]<200) ink++;
    if (ink < Math.max(2,width*.006)) continue;
    if (first < 0 || y-last>gap) {
      if (first>=0) bands.push([first,last]);
      first=y;
    }
    last=y;
  }
  if (first>=0) bands.push([first,last]);
  const samples = [signature(gray,width,height), signature(corrected,width,height)];
  // Limit work on photographs containing a full page of text.
  if (bands.length>1 && bands.length<=16) {
    for (let i=0; i<bands.length; i++) {
      for (let j=i; j<Math.min(i+3,bands.length); j++) {
        const top=bands[i][0], bottom=bands[j][1]+1;
        if (bottom-top<12) continue;
        samples.push(signature(corrected.subarray(top*width,bottom*width),width,bottom-top));
      }
    }
  }
  // Option cards can be displayed in two columns even when the source bank
  // stores a vertical strip. Extract ink clusters in each column separately.
  for (const cutoff of [90, 175]) {
    for (const side of [0, 1]) {
      const x0 = Math.floor(width * side / 2), x1 = Math.floor(width * (side+1) / 2);
      let top = -1, last = -1, left = x1, right = x0;
      function finish() {
        const w = right-left+1, h = last-top+1;
        if (top < 0 || w < 12 || h < Math.max(16,height*.045)) return;
        const pixels = new Uint8Array(w*h);
        for (let y=0; y<h; y++) {
          for (let x=0; x<w; x++) pixels[y*w+x] = gray[(top+y)*width+left+x] < cutoff ? 0 : 255;
        }
        samples.push(signature(pixels,w,h));
      }
      for (let y=0; y<height; y++) {
        let min=x1, max=x0, count=0;
        for (let x=x0; x<x1; x++) {
          if (gray[y*width+x] >= cutoff) continue;
          min=Math.min(min,x); max=x; count++;
        }
        if (count < 3) continue;
        if (top<0 || y-last > Math.max(4,height*.018)) {
          finish();
          top=y; left=x1; right=x0;
        }
        last=y; left=Math.min(left,min); right=Math.max(right,max);
      }
      finish();
    }
  }
  return samples.filter(Boolean);
}

export function rankImages(samples, records) {
  if (!samples.length) return [];
  const ranked = records.map(([file, ids, aspect, encoded]) => {
    const ref = Uint8Array.from(atob(encoded), char => char.charCodeAt(0));
    let best = 0;
    for (const sample of samples) {
      const ratio = Math.abs(Math.log(sample.aspect/aspect));
      if (ratio > 0.75) continue;
      let dot = 0, norm = 0, refNorm = 0, sumA = 0, sumB = 0;
      for (let i = 0; i < ref.length; i++) {
        const a = sample.bins[i], b = ref[i];
        dot += a*b;
        norm += a*a;
        refNorm += b*b;
        sumA += a;
        sumB += b;
      }
      // Remove mean ink density so dark backgrounds cannot dominate a match.
      const n = ref.length;
      const variance = (norm - sumA*sumA/n) * (refNorm - sumB*sumB/n);
      if (variance <= 0) continue;
      const score = (dot - sumA*sumB/n) / Math.sqrt(variance) * Math.exp(-0.45 * ratio);
      best = Math.max(best,score);
    }
    return {file, ids, score:best};
  }).filter(row => row.score >= .60).sort((a,b) => b.score-a.score);
  const seen = new Set();
  return ranked.filter(row => {
    const key = row.ids.join(',');
    if (seen.has(key)) return false;
    seen.add(key);
    return true;
  }).slice(0,3);
}
