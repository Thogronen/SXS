(() => { const R = document.querySelector('.R'); const rb = R.getBoundingClientRect(); const out = [];
  R.querySelectorAll('*').forEach(e => { const b = e.getBoundingClientRect(); if (!b.width || !b.height) return;
    if (b.bottom > rb.bottom + 1 || b.right > rb.right + 1) out.push('OUT ' + e.tagName + '.' + e.className + ' ' + (e.textContent||'').trim().slice(0,30) + ' b=' + Math.round(b.bottom - rb.top) + ' r=' + Math.round(b.right - rb.left)); });
  document.querySelectorAll('.pan,.card').forEach(p => { const pb = p.getBoundingClientRect(); p.querySelectorAll('*').forEach(e => { const b = e.getBoundingClientRect(); if (!b.width) return;
    if (b.bottom > pb.bottom + 2 || b.right > pb.right + 2) out.push('OVER ' + (p.querySelector('h2,h3,b')||{}).textContent + ' <- ' + e.tagName + '.' + e.className + ' ' + (e.textContent||'').trim().slice(0,25) + ' by ' + Math.round(Math.max(b.bottom - pb.bottom, b.right - pb.right))); }); });
  return out.length ? out.slice(0, 25).join('\n') + '\n(' + out.length + ')' : 'fits'; })()
