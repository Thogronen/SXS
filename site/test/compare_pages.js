// Paste into the console of BOTH relic pages (the site's #/relics and notes/relic_app.html), with the same marks and
// stats set in each and the same window width. It clicks through the setups and keeps one fingerprint of the drawn
// cards, "what to wear" lists and set tables per setup in window.compared. Equal lists = same page.
window.compared = null;
(async () => {
  const sleep = (ms) => new Promise(r => setTimeout(r, ms));
  const hash = (s) => { let h = 2166136261; for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619); return (h >>> 0).toString(16); };
  const settled = async () => {
    await sleep(100);
    while (document.getElementById("status").textContent || document.querySelector("#out.stale")) await sleep(100);
  };
  const click = async ([row, label]) => {
    const all = [...document.querySelectorAll("#controls button")];
    let b;
    if (row === "view") b = all.find(x => x.closest(".views:not(.elements)") && x.textContent === label);
    else if (row === "elem") b = all.find(x => x.closest(".elements") && x.textContent.endsWith(label));
    else if (row === "mark") b = document.querySelector("#controls .chip.mark");
    else {
      const inRow = all.filter(x => x.closest(".ctl")?.firstElementChild.textContent === row);     // "#2": the row's third
      b = label[0] === "#" ? inRow[+label.slice(1)] : inRow.find(x => x.textContent.trim().startsWith(label));
    }
    if (!b) throw new Error("no button " + row + " " + label);
    b.click();
    await settled();
  };
  const R = (n) => ["Region", n + " ·"];
  const setups = [
    [], [R(1)], [["Class", "#2"]], [["Fight", "PvP"]], [["Fight", "PvE"], R(3)], [["Show", "Only mine"]],
    [["Show", "Everything"], ["elem", "All"]], [R(4), ["Class", "#3"], ["elem", "Water"]], [["Stars up to", "3★"]],
    [["view", "Sets"]], [["Sets from", "All"], ["Class", "Any class"], ["elem", "All"]], [["Fight", "PvP"], R(2), ["Sets from", "Cinder"]],
    [["view", "Relics"], ["Fight", "PvE"], R(5), ["Class", "#4"], ["Stars up to", "6★"]], [["mark"]], [["mark"], R(8), ["elem", "Fire"]],
  ];
  const out = [];
  await settled();
  for (const [n, steps] of setups.entries()) {
    try { for (const s of steps) await click(s); }
    catch (e) { out.push(`${n}: ${e.message}`); continue; }
    const q = (s) => document.querySelectorAll("#out " + s).length;
    out.push(`${n}: cards=${q(".r")} wear=${q(".wear")} sets=${q(".set")} pick=${q(".r.pick")} ${hash(document.getElementById("out").innerHTML)} ${hash(document.getElementById("controls").innerHTML)}`);
  }
  window.compared = out;
})();
"started";
