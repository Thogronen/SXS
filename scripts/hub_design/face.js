// your face for the phone bar, taken from your own character as you look now. The home draws it (it has the character), every other phone page shows the last one
const FACE = { show() { try { const u = localStorage.getItem('sxs.face'); if (/^data:image\/(png|webp);base64,[\w+/=]+$/.test(u || '')) document.documentElement.style.setProperty('--face', `url(${u})`); } catch {} },
  draw() { const who = { ...YOU.now(), w: '' }, cv = document.createElement('canvas'); cv.width = 420; cv.height = 420; this.f?.free(); clearTimeout(this.w); const f = this.f = new Figure(cv, @FS, @FX, @FY); let n = 0;
    const go = () => { if (this.f !== f) return; if (!f.gl || ++n > 60) return f.free(); if (!f.frame({ who, clip: 'front1', t: 0, tw: 0 }) || f.lost) return this.w = setTimeout(go, 200); const o = document.createElement('canvas'); o.width = o.height = 112; const g = o.getContext('2d'); g.imageSmoothingQuality = 'high'; g.drawImage(cv, 0, 0, 112, 112); f.free(); this.f = null; try { localStorage.setItem('sxs.face', o.toDataURL('image/webp', .92)); } catch {} document.documentElement.style.setProperty('--face', `url(${o.toDataURL('image/webp', .92)})`); };
    go(); } };
FACE.show();
