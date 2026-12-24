// Fantomon page: tiers per class, what to invest in, how to keep up. Data: {model, pets} from scripts\pet_page.py.
function startPets(D) {
  const M = D.model, PETS = D.pets;
  const el = (t, a, ...k) => { const e = document.createElement(t); for (const [n, v] of Object.entries(a || {})) n === "class" ? e.className = v : e.setAttribute(n, v); for (const c of k.flat()) e.append(c); return e; };
  const html = (t, s) => { const e = el(t); e.innerHTML = s; return e; };
  const ver = (v) => `<span class="ver ${v}" title="${{T: "read from the game tables", M: "output of the battle model", A: "assumed / not verifiable from the tables"}[v]}">${v}</span>`;
  let view = "tiers", cls = "Fashi", pick = null, region = 1, mineOnly = false, fpet = null;
  const store = (f) => { try { return f(); } catch (e) { return null; } };
  const OWN = new Set(JSON.parse(store(() => localStorage.getItem("pets_own")) || "[]")), saveOwn = () => store(() => localStorage.setItem("pets_own", JSON.stringify([...OWN])));
  const IC = D.icons, REG = D.regions;
  const NAME = M.classes;
  const crystals = { Epic: "2 Summon Crystals (15 Universal Epic shards cost 1; 30 shards)", Legendary: "18 Summon Crystals", Mythic: "60 Summon Crystals" };
  const short = { Epic: "2 crystals", Legendary: "18 crystals", Mythic: "60 crystals" };
  const NOTE = {
    Hexitty: "One Fire hit per turn on the nearest enemy; each Ghostfire stack (one per turn, up to 10) adds 20% to the hit, and the DMG Boost comes at 4 stacks. Weak in short fights, strong once the stacks are up.",
    Nyxarchon: "Dark hit on the target and enemies 2 squares around, twice per 2 turns, with DEF -10% per stack (3 stacks).",
    Zeioletus: "Light hit on the target and 1 square around, twice per 2 turns, +20% against large targets (assumed: bosses with a Resilience bar).",
    Terragon: "Most of its score is survival: a 50% chance each turn to cut the target's ATK by 25% (the adult form cuts only 18%).",
    Kels: "Water hit once a turn that also dispels 1 buff (dispel not modelled).",
    Sylvaerie: "Own ATK and SPD up each turn: modelled as a stat buff.", Armopi: "DEF Up stacks, then a shield every third turn.",
    Herbote: "Heals when below 80% HP, once per battle (assumed); strongest for tanks.", Mandragora: "Heals one ally once per Technique used on allies, yourself included; fires only if your skills include a heal. Not scored yet: needs team mode.", Boaro: "Shield after every 15% of max HP lost, up to 5 times.",
    Falko: "Physical hit on the target and 1 square around; the weakest damage skill.", Chomusuke: "Physical hit; 50% to cut DEF 15% for 1 turn.",
    "Brave Duck": "Physical hit on the target and 2 squares around, once a turn; Quacked cuts ATK and DEF a little for 1 turn.",
    Mumpkin: "Physical hit that also heals you, twice per 2 turns (one heal a turn).",
    Aegiswing: "Guardian Angel: a lethal hit leaves 1 HP once (or it ends after 3 turns), then 50% of lost HP comes back and Power Unsealed (crit rate and accuracy) starts.",
    Pandarial: "Takes 1 turn off every Technique cooldown and gives a DMG Boost all fight. A different skill set may suit it (you cast a turn earlier); not tried yet.",
    Prismora: "Fires on Techniques that neither damage nor summon (a heal, shield or buff); at 4 stacks a once-per-battle save from lethal damage. Needs a support kit: not scored beyond stats until team mode.",
    "Luminarch Steed": "Less damage taken for 3 turns plus Block Rate.", "Cabbage Dog": "Sleep stacks on yourself each turn (DEF up), then Pava at 7 (ATK and DEF up) for the rest of the fight. Slow start, strong in long fights; the flat part fades at higher levels."
  };
  const AV = D.avail || {};
  const dayOne = () => new Date((P.day1 || D.day1) + "T00:00:00Z");
  const today = () => { const n = new Date(); return Math.floor((Date.UTC(n.getFullYear(), n.getMonth(), n.getDate()) - dayOne().getTime()) / 864e5) + 1; };       // server day, assuming day 1 = D.day1
  const fmtDay = (d) => new Date(dayOne().getTime() + (d - 1) * 864e5).toISOString().slice(0, 10);
  const COLS = ["own", "Purple", "Orange", "Gold", "Red", "Rainbow"], COLLABEL = ["As obtained", "Epic", "Legendary", "Mythic", "Divine", "Chroma"], MATNAME = { 1540: "wool", 1550: "egg", 1530: "essence" };
  let colour = 0, skl = 0, every = true;      // every = the tier list shows each Fantomon at every skill colour it can reach
        // 0 = the region's pet level (pet level = pet skill level)
  const QC = { Blue: "#4a90e2", Purple: "#9b59d0", Orange: "#e8862e", Gold: "#d9ac1f", Red: "#d64541", Rainbow: "#2fa7a0" };      // the relic page's quality colours (view.js)
  const matIcon = (id) => `<img class="mat-i" src="${IC.mat[id]}" title="${MATNAME[id]}" alt="${MATNAME[id]}">`;
  // tier numbers come from the region model (that island's bosses, pets at the level cap of its last rank, skill colour chosen); invest and plans stay the Elite I baseline
  const cur = () => {
    const B = M.by_class[cls], R = (M.by_region[region] || {})[cls];
    if (!R) return B;
    const res = {}, col = {};
    const LV = (skl && R.res_lv && R.res_lv[skl]) || {};      // other assist skill levels exist only for Fantomon whose skill is modelled
    for (const [n, o] of Object.entries(R.res)) { const k = (colour && o[COLS[colour]]) ? COLS[colour] : Object.keys(o)[0]; res[n] = (LV[n] && LV[n][k]) || o[k]; col[n] = k; }      // colour 0 = as obtained (the first key is the pet's own colour)
    return Object.assign({}, B, { resAll: R.res, level: R.level, skill_level: R.skill_level, g: R.g, base: R.base, res, col, sub: R.sub, lineup: R.lineup[colour], invest: Object.assign({}, B.invest, R.invest) });
  };
  const slotsOpen = () => 1 + [40, 70, 100, 120].filter(l => P.level >= l).length;
  function lineupView(out) {
    const C = cur(), nsub = Math.min(3, slotsOpen() - 1);
    out.append(html("section", `<h2>What a sub slot gives <span>${ver("M")}</span></h2><p>A pet in a sub slot adds <b>half of its stats</b> and its skill does <b>not</b> fire; only the main pet casts. Every pet of one quality has the <b>same stats</b> (one curve per quality), so a sub slot is judged by quality and level only, not by which pet. Slot 1 is open from the start; slots 2, 3, 4 and 5 open at player level 40, 70, 100 and 120 ${ver("T")}. At player level ${P.level} you have <b>${slotsOpen()} slot${slotsOpen() > 1 ? "s" : ""}</b> open (the model has 3 sub slots at most).</p>`));
    const t = el("table", { class: "t" }, html("tr", "<th>Quality in a sub slot (level 50)<th class=n>Kill speed<th class=n>Survival<th class=n>Score"));
    const seen = {};
    for (const p of PETS) { if (seen[p.quality]) continue; seen[p.quality] = 1; const r = C.sub[p.name]; t.append(html("tr", `<td>${p.quality} (for example ${p.name})<td class=n>+${r[0]}%<td class=n>+${r[1]}%<td class=n>${r[2].toFixed(1)}`)); }
    out.append(el("section", {}, t));
    const L = el("table", { class: "t" }, html("tr", "<th>Slots<th>Best lineup, any pets<th class=n>Kill speed<th class=n>Survival<th class=n>Score<th class=n>Gain from the slot"));
    let prev = null;
    for (const n of [0, 1, 2, 3]) { const l = C.lineup[n]; L.append(html("tr", `<td>main + ${n} sub<td>${l.main}${l.subs.length ? " + " + l.subs.join(", ") : ""}<td class=n>+${l.fast}%<td class=n>+${l.long}%<td class=n>${l.score.toFixed(1)}<td class=n>${prev === null ? "-" : "+" + (l.score - prev).toFixed(1)}`)); prev = l.score; }
    out.append(el("section", {}, html("h2", `Best lineup for ${NAME[cls]} <span>exact model runs ${ver("M")}</span>`), L));
    const own = PETS.filter(p => OWN.has(p.name));
    const rows = [];
    if (!own.length) rows.push("<p>Mark the Fantomon you own (right-click a card on the Tier list) to see your own lineup here.</p>");
    else {
      const mod = own.filter(p => p.modelled).sort((a, b) => C.res[b.name][2] - C.res[a.name][2]);
      const main = mod[0] || own[0];
      const subs = own.filter(p => p !== main).sort((a, b) => C.sub[b.name][2] - C.sub[a.name][2]).slice(0, nsub);
      const sc = (mod[0] ? C.res[main.name][2] : C.sub[main.name][2]) + subs.reduce((a, p) => a + C.sub[p.name][2], 0);
      rows.push(`<p>Main <b>${main.name}</b>${subs.length ? ", subs " + subs.map(p => `<b>${p.name}</b>`).join(", ") : ""}: about <b>${sc.toFixed(0)}</b> points (the sum of the main's score and each sub's, a little high against the exact run, by about 3 to 5%) ${ver("A")}.</p>`);
    }
    out.append(html("section", `<h2>Your own lineup <span>with ${nsub} sub slot${nsub === 1 ? "" : "s"} open</span></h2>${rows.join("")}`));
  }
  function scored(all) {
    const C = cur(), r = C.res, mod = PETS.filter(p => p.modelled);
    const ra = C.resAll;
    const rows = [];
    for (const p of PETS) {
      if (all && ra && p.modelled && ra[p.name]) for (const [c, v] of Object.entries(ra[p.name])) rows.push(Object.assign({}, p, { fast: v[0], long: v[1], sc: v[2], col: c, up: c !== Object.keys(ra[p.name])[0] }));
      else rows.push(Object.assign({}, p, { fast: r[p.name][0], long: r[p.name][1], sc: r[p.name][2], col: C.col && C.col[p.name] }));
    }
    const best = Math.max(...rows.filter(p => p.modelled).map(p => p.sc));
    return rows.map(p => Object.assign(p, { tier: !p.modelled ? "?" : p.sc >= .75 * best ? "S" : p.sc >= .5 * best ? "A" : p.sc >= .25 * best ? "B" : "C" })).sort((a, b) => b.sc - a.sc);
  }
  function card(p) {
    const c = el("div", { class: "pk q-" + p.quality + (pick === p.name ? " sel" : "") + (OWN.has(p.name) ? " have" : ""), });
    const cv = M.curve[p.quality] && M.curve[p.quality][cur().level], k = (n) => cv ? Math.round(cv[n]).toLocaleString() : "";
    const sg = (n) => (n >= 0 ? "+" : "") + n;
    c.innerHTML = `<img class="pi" src="${IC.pet[p.name] || ""}" alt=""><b class="nm">${p.name}</b><small class="lv">Lv ${cur().level}</small><img class="mat" src="${IC.mat[M.apt_material[p.abil][0]]}" title="feeds on ${MATNAME[M.apt_material[p.abil][0]]}" alt="feeds on ${MATNAME[M.apt_material[p.abil][0]]}">` + (p.col ? `<span class="skc" style="--c:${QC[p.col] || "#888"}" title="${COL_NAME[p.col]} skill"></span>` : "") +
      (cv ? `<table class="st4"><tr><td>ATK<td>${k("Attack")}<tr><td>HP<td>${k("MaxHp")}<tr><td>DEF<td>${k("Defence")}<tr><td>SPD<td>${k("Speed")}</table>` : "") +
      (p.event ? `<span class="gift ${p.evstat === "ended" ? "gone" : ""}" title="${p.event.replace(/"/g, "&quot;")}">\u{1F381}</span>` : "") + (p.modelled ? "" : `<span class="tag no">stats only</span>`) +
      `<div class="tip"><b>${p.skill}</b>${p.col ? ` <span class="tag sk" style="--c:${QC[p.col] || "#888"}">${COL_NAME[p.col]}</span>` : ""} <small>pet level ${cur().skill_level || cur().level} (skill value level)</small><p>${p.text || "No skill description."}</p>` +
      (p.adult ? `<p><small>Adult form: ${p.adult}</small></p>` : "") +
      (() => { const q = ((M.skill || {})[p.quality] || {})[p.col]; return p.modelled && q ? `<p>Reaching this colour costs <b>${q.toLocaleString()}</b> of its own shards from the colour it comes with.</p>` : ""; })() +
      (() => { const mm = (((M.mods || {})[region] || {})[p.name] || {}), mk = (p.col && mm[p.col]) ? p.col : Object.keys(mm)[0]; const L = mm[mk] || []; return L.length ? `<table class="mods">${L.map(r => `<tr><td>${r[0]}<td>${r[1]}`).join("")}</table>` : ""; })() +
      `<p>${p.modelled ? `Score <b>${p.sc.toFixed(0)}</b>: kill speed ${sg(p.fast)}%, survival ${sg(p.long)}%` : "Skill not scored: stats floor only"}</p>${p.event ? `<p><small>${p.event}</small></p>` : ""}</div>`;
    c.onclick = () => { pick = pick === p.name ? null : p.name; draw(); };
    c.oncontextmenu = (e) => { e.preventDefault(); OWN.has(p.name) ? OWN.delete(p.name) : OWN.add(p.name); saveOwn(); draw(); };
    return c;
  }
  function detail(p) {
    const d = el("section", { class: "det" });
    const o = (t) => `<p><b>${t}</b>`;
    d.innerHTML = `<h2>${p.name} <span>${p.quality}, ${p.shards} shards to merge. Eats ${p.plot}; the label ${p.type} only picks that farm and the filter, it does not change the fight</span></h2>` +
      `<p><b>${p.skill}</b> (assist skill) ${ver("T")}<br><span class="d">${p.text}</span>` +
      (p.adult ? `<p><b>Adult form (level 100) assist skill:</b> <span class="d">${p.adult}</span>` : "") +
      `<p><b>In the model:</b> ${NOTE[p.name] || ""} ${ver("M")}` +
      `<p><b>Where to get it:</b> ${sourceOf(p)}`;
    return d;
  }
  function sourceOf(p) {
    if (p.event) return p.event + ` ${ver("T")}`;
    const s = [];
    if (p.quality === "Mythic") s.push(`Summon Crystal shop (weekly), 60 crystals for the whole Fantomon ${ver("T")}`);
    if (p.quality === "Legendary") s.push(`Summon Crystal shop (weekly), 18 crystals, 1 per week; or 3 Universal Legendary shard packs (20 shards for 6 crystals each): the client merge check counts only the pet's own shards, so universal shards may only pay skill colour steps ${ver("A")}`);
    if (p.quality === "Epic") s.push(`Universal Epic shards: 15 for 1 crystal, 2 packs = 30 shards: universal shards are proven for skill colour steps only (the client merge check counts the pet's own shards) ${ver("A")}`);
    if (["Epic"].includes(p.quality) || ["Zeioletus", "Terragon", "Sylvaerie", "Armopi", "Herbote"].includes(p.name)) s.push(`Fantomon Chest (Bond Trinket): whole Fantomon or 3 shards, shared with ${p.quality === "Epic" ? "2" : "4"} others ${ver("T")}`);
    if (p.name === "Kels") s.push(`Arena shop (weekly): 10 shards for 7,000 Arena Tokens, 2 a week ${ver("T")}; not in the chest`);
    if (["Nyxarchon", "Aegiswing"].includes(p.name)) s.push(`also the paid Shard Selection Chest ${ver("T")}`);
    return s.join("<br>");
  }
  // ------------------------------------------------------------ views
  function tiers(out) {
    const sc = scored(every), b = cur().base;
    { const R = (M.by_region[region] || {})[cls], G = REG[region];
      if (R) out.append(html("section", `<p><b>${G.name}</b> as a ${NAME[cls]}: your Elite I sheet with Attack, Defence, HP and Speed grown x${R.g} to this island's last rank and level cap (your own base curve; gear assumed to keep pace) against this island's own bosses, Fantomon at level ${R.level} (the cap at the island's last rank), their skills from that rank's own tables, no region scale on pets or skills. ${every ? "Every Fantomon is shown at each skill colour it can reach (a card per colour)." : `Skill colour: ${COLLABEL[colour]}${colour ? " (a Fantomon that already has a higher colour keeps it)" : ""}.`} <b>Pet level ${R.skill_level}</b> (the region cap; also the level the skill's value table is read at, client code PT047e; the colour is the skill rank). ${ver("M")}</p>`)); }
    out.append(html("p", `<b>What-if Fantomon in the main slot.</b> Each card shows how much faster you kill and how much longer you last than with no Fantomon, averaged over this island's bosses. The score is how much your fight margin grows: kill speed and survival count the same, no class weighting.`));
    for (const t of ["S", "A", "B", "C", "?"]) {
      const row = sc.filter(p => p.tier === t);
      if (!row.length) continue;
      const lab = t === "?" ? "Skill not scored" : t;
      out.append(el("section", {}, html("h2", `Tier ${lab} <span>${{ S: "within 25% of the best", A: "50-75% of the best", B: "25-50%", C: "under 25%", "?": "the skill is a buff or status whose size is not readable; these show the stats floor only, so they could be better" }[t]}</span>`),
        el("div", { class: "icons" }, row.filter(p => !mineOnly || OWN.has(p.name)).map(card))));
    }
    if (pick) out.append(detail(PETS.find(p => p.name === pick)));
    out.append(html("p", `Fights without a Fantomon, time to kill / time to die (game time units): ` + M.bosses.map((k, i) => `${k.replace("boss ", "")} ${b[i][0].toLocaleString()} / ${b[i][1].toLocaleString()}`).join("; ") + `. ${ver("M")}`));
  }
  function invest(out) {
    const I = cur().invest, sc = scored().filter(p => p.modelled && !p.event);
    const top = sc.slice(0, 3).map(p => p.name).join(", ");
    out.append(html("section", `<h2>Order of investment for ${NAME[cls]} <span>numbers below are model output ${ver("M")}</span></h2><ol>
<li><b>Get any Fantomon into the main slot first.</b> Even a stats-only Epic one adds about ${I.share_cap.Purple["1.0"]} points; a good damage skill adds 10-50. The cheapest good one: <b>Kels</b> (18 crystals, or Arena shards), then <b>Terragon</b> or <b>Zeioletus</b>.</li>
<li><b>Level the main Fantomon with treats.</b> The cap is your rank's level cap (50 at Elite I, 60 at Bronze 2, 70 at Bronze 3, tracking the player cap). Level 30 to 50 adds about ${(I.level.Kels["50"] - I.level.Kels["30"]).toFixed(1)} points for Kels, 30 to 60 about ${(I.level.Kels["60"] - I.level.Kels["30"]).toFixed(1)}. Stats grow faster the higher the level, so levels are the best long-run sink. ${ver("M")}</li>
<li><b>Raise the assist skill's colour</b> (quality), not its stars inside a colour: the model sees no change between ranks of the same colour, a jump at each new colour (table below). ${ver("M")}</li>
<li><b>Fill the 3 sub slots with the highest-quality Fantomon you own.</b> Subs give 50% of their stats, no assist skill. Others owned give 20%. ${ver("T")}</li>
<li><b>Aptitude tree (wool / egg / essence): keep it fed in every slot you use.</b> Modelled now (My plan tab): the first 250 blue-wool equivalents on one Fantomon add about ${(I.aptitude.Purple.score["1.0"]["0"]["250"] - I.aptitude.Purple.score["1.0"]["0"]["0"]).toFixed(0)} points in the main slot (Epic) and ${(I.aptitude.Purple.score["0.5"]["0"]["250"] - I.aptitude.Purple.score["0.5"]["0"]["0"]).toFixed(0)} in a sub slot, more than most steps above. Pages 1-2 cost ${I.aptitude.Purple.total.toLocaleString()} in all and are the same for every Fantomon. ${ver("M")}</li></ol>`));
    const lv = el("table", { class: "t" }, html("tr", "<th>Fantomon<th class=n>Level 30<th class=n>40<th class=n>50 (cap now)<th class=n>60"));
    for (const [n, v] of Object.entries(I.level)) lv.append(html("tr", `<td>${n}<td class=n>${v[30]}<td class=n>${v[40]}<td class=n>${v[50]}<td class=n>${v[60]}`));
    out.append(el("section", {}, html("h2", "Score by Fantomon level <span>Elite I baseline (Golem, Geocrusher); score = gain in fight margin (kill speed and survival counted equally), % points</span>"), lv));
    const rk = el("table", { class: "t" }, html("tr", "<th>Fantomon<th>Skill rank: score"));
    for (const [n, v] of Object.entries(I.rank)) rk.append(html("tr", `<td>${n}<td>` + Object.entries(v).map(([r, s]) => `rank ${r}: ${s}`).join(" &middot; ")));
    out.append(el("section", {}, html("h2", "Score by assist skill rank <span>Elite I baseline; Epic 3-5, Legendary 6-9, Mythic 10-15 (rank 1-2 is Rare)</span>"), rk,
      html("p", `Own-shard cost per rank step in the table (CostPetPiece): Epic ranks 30, Legendary ranks 90, Mythic ranks 210, Divine 330. Whether it is charged per step is assumed. ${ver("A")}`)));
    const sh = el("table", { class: "t" }, html("tr", "<th>Quality of a stats-only Fantomon<th class=n>Main slot 100%<th class=n>Sub slot 50%<th class=n>Idle 20%"));
    for (const [q, v] of Object.entries(I.share_cap || {})) sh.append(html("tr", `<td>${{ Purple: "Epic", Orange: "Legendary", Gold: "Mythic" }[q]}<td class=n>${v["1.0"]}<td class=n>${v["0.5"]}<td class=n>${v["0.2"]}`));
    out.append(el("section", {}, html("h2", "What a slot is worth from stats alone"), sh,
      html("p", `At this island's level cap. Slot shares 100% / 50% / 50% / 50% for the lineup, 20% for the rest. ${ver("T")} Stats scale with the Fantomon's quality curve, not its type: all Epic Fantomon give the same stats. ${ver("T")}`)));
  }
  const DEF = { day1: D.day1, level: 50, fruit2: true, arenaRank: 100, fightsPerDay: 5, winPct: 100, defenceWins: 0, donations: 3, guildShopLevel: 3, guildReserve: 0, vault: true, useUniversal: true,
    stock: { tokens: 0, guildTokens: 0, crystals: 0, trinkets: 0, dawnium: 0, kelsShards: 0 }, goals: ["Kels"], pot: {}, shards: {}, slot: {}, apt: {} };
  const P = Object.assign({}, DEF, store(() => JSON.parse(localStorage.getItem("sxs_profile_pets_v1"))) || {});
  P.stock = Object.assign({}, DEF.stock, P.stock);
  const saveP = () => store(() => localStorage.setItem("sxs_profile_pets_v1", JSON.stringify(P)));
  function goalOrder() {                       // Kels first (cheap by Arena), then Legendary by score, then Mythic by score
    const sc = scored().filter(p => p.modelled && !p.event && p.quality !== "Epic");
    return ["Kels", ...sc.filter(p => p.quality === "Legendary" && p.name !== "Kels").map(p => p.name), ...sc.filter(p => p.quality === "Mythic").map(p => p.name)];
  }
  const FEED = { Attacker: ["wool", "Sheepfold", "Stone Sheep (800 Guild Tokens at Shop level 3; Cotton Sheep 2,400 at level 5)"], Tank: ["eggs", "Roost", "Steely Chicken (800; Dawn Chicken 2,400 at level 5)"], Assistance: ["essence", "Garden", "Resilient Sprout (800; Hopeful Bud 2,400 at level 5)"] };
  function potentialSection() {
    const C = cur(), PO = C.invest.potential, AP = C.invest.aptitude_type, E = D.econ, SK = D.model.skill;
    const subScore = {}; for (const p of PETS) if (!subScore[p.quality] && C.sub[p.name]) subScore[p.quality] = C.sub[p.name][2];
    for (const k of ["pot", "shards", "slot", "apt", "colour"]) P[k] = P[k] || {};
    const A = potentialAdvice(Object.assign({}, P, { owned: [...OWN] }), PO, subScore, PETS, E, AP, SK);
    const sec = el("section", {}, html("h2", `Upgrades for the Fantomon you own: shards, Potential and aptitude <span>${ver("T")} rules, ${ver("M")} points</span>`));
    sec.append(html("p", `<b>Extra shards have one use:</b> the colour steps of the pet's assist skill (Rare, Epic, Legendary, Mythic, Divine, Chroma, the game's colour ladder; each step makes the skill stronger and costs that Fantomon's own shards). A Fantomon's skill starts one colour below the Fantomon: ${["Epic", "Legendary", "Mythic"].map(q => `${q === "Epic" ? "an" : "a"} ${q} one starts ${COL_NAME[Object.keys(SK[q])[0]]} and needs ${Object.entries(SK[q]).filter(([c, v]) => v > 0).map(([c, v]) => `${v} for ${COL_NAME[c]}`).join(", ")}`).join("; ")}. Shards beyond that do nothing for the pet ${ver("T")}. <b>Potential is not bought:</b> level L turns on once the shards you spent on skill colours reach 30 x L (to level 30; 930-1,440 for 31-40), then you press activate in the Potential panel (no cost is shown in the client). So Potential tops out at level ${["Epic", "Legendary", "Mythic"].map(q => `${potCap(PO[POT_Q[q]].cost, Math.max(...Object.values(SK[q])))} for ${q}`).join(", ")} (one fight skill assumed ${ver("A")}). It raises the slot share and so the combat rating, through stats only. <b>The Potential panel is locked for you for now:</b> its function opens when the story PetTongdiao has been played once <i>or</i> map 19 region 76 is 100% cleared (read from the raw table: OR). The story starts when you touch the Cat Girl Doll NPC, and that NPC stands inside region 76 itself (Harpadia, Paragon III, level 178, needs level 180 to enter), so both routes mean getting to that region ${ver("T")}. Until then Potential is worth nothing; the shards you put into skill colours still count, so nothing is lost by waiting.</p>`));
    if (!A.rows.length) { sec.append(html("p", "Mark a Fantomon as owned (right-click a card in the Tier list) to plan it.")); return sec; }
    const t = el("table", { class: "t" }, html("tr", "<th>Fantomon<th>Slot<th class=n>Aptitude spent<th class=n>Next 250 adds<th>Skill colour reached<th class=n>Potential unlocked<th class=n>Activated<th class=n>Free points<th>Next colour step<th class=n>Potential points per shard<th class=n>Points now"));
    const best = Math.max(...A.merges.map(m => m.perShard));
    for (const r of A.rows.sort((a, b) => b.aptPer100 - a.aptPer100)) {
      const sl = el("select", {}, [["sub", "Sub (50%)"], ["main", "Main (100%)"]].map(([v, l]) => { const o = el("option", { value: v }, l); if (v === r.slot) o.selected = true; return o; })); sl.onchange = () => { P.slot[r.name] = sl.value; saveP(); draw(); };
      const cs = el("select", {}, r.cols.map(c => { const o = el("option", { value: c }, COL_NAME[c]); if (c === r.colour) o.selected = true; return o; })); cs.onchange = () => { P.colour[r.name] = cs.value; saveP(); draw(); };
      const mk = (obj, key, max) => { const i = el("input", { type: "number", min: 0, max, value: obj[key] || 0, style: "width:70px" }); i.onchange = () => { obj[key] = Math.max(0, Math.min(max, +i.value || 0)); saveP(); draw(); }; return i; };
      const tr = el("tr", {}, [el("td", {}, `${r.name} (${r.quality}, ${p_type(r.name)})`), el("td", {}, sl), el("td", {}, mk(P.apt, r.name, r.aptTotal)),
        html("td", r.aptNext ? `+${r.aptNext.toFixed(1)}` : "done"), el("td", {}, cs), html("td", r.cap), el("td", {}, mk(P.pot, r.name, r.cap)), html("td", r.free > 0.05 ? `+${r.free.toFixed(1)} (press activate)` : "-"),
        html("td", r.next ? `${r.next}: ${r.need} shards, Potential up to ${r.capN}${r.affordable ? " (you have enough)" : ""}` : "last colour"), html("td", r.next ? r.perShard.toFixed(3) + (r.perShard < best ? ` (merging: ${best.toFixed(3)})` : "") : "-"), html("td", r.aptNow.toFixed(1))]);
      for (const c of [...tr.children]) if (!c.className) c.className = "n"; for (const i of [0, 1, 4, 8]) tr.children[i].className = "";
      t.append(tr);
    }
    sec.append(t, html("p", `<small>Points = the model's score for a stats-only Fantomon of that quality at level 50 (kill speed and survival as in the tier list), measured at aptitude spends of 0 to ${AP.Tank.Purple.total.toLocaleString()} and Potential 0, 20 and 40, linear in between ${ver("A")}; "per shard" counts only the Potential gained by the colour step, not the skill's own effect (Invest tab). Aptitude order: cheapest gain per cost inside the open pages; a node needs every node before it at level 10; page 3 needs Expert I ${ver("T")}. The game adds the Fantomon's stats as the model already does for pet level; <b>not checked in game</b>: compare your power before and after one node. Materials come from the farms (notes\\farming.md). </small>`));
    return sec;
  }
  const p_type = (n) => (PETS.find(p => p.name === n) || {}).type;
  function feedSection() {
    const goals = P.goals.filter(g => !OWN.has(g)).map(g => PETS.find(p => p.name === g)).filter(Boolean);
    const fam = {};
    goals.forEach(p => (fam[p.type] = fam[p.type] || []).push(p.name));
    const rows = Object.entries(fam).map(([t, n]) => `<tr><td>${n.join(", ")}<td>${t}<td>${FEED[t][0]} from the ${FEED[t][1]}<td>${FEED[t][2]}`).join("");
    return html("section", `<h2>What your goals eat <span>${ver("T")} for the families, the farm numbers are in notes\\farming.md</span></h2><p>The pet's label (Attacker, Tank, Assistance) does not change the fight. It picks the <b>material family its ability tree eats</b>, which is the farm you must run and the item you buy in the guild shop. Level comes from treats (any pet). Guild Tokens spent on these seeds, chicks and sheep compete with the Bond Trinkets above, so set the "kept back for farming" number.</p>${rows ? `<table class=t><tr><th>Goal pets<th>Label<th>Ability materials<th>Guild shop item</tr>${rows}</table>` : "<p>No unowned goal selected.</p>"}`);
  }
  function plan(out) {
    const num = (obj, k, label, w) => { const i = el("input", { type: "number", value: obj[k], style: `width:${w || 80}px` }); i.onchange = () => { obj[k] = +i.value || 0; saveP(); draw(); }; return el("label", { style: "display:inline-block;margin:3px 12px 3px 0" }, label + " ", i); };
    const chk = (k, label) => { const i = el("input", { type: "checkbox" }); i.checked = !!P[k]; i.onchange = () => { P[k] = i.checked; saveP(); draw(); }; return el("label", { style: "display:inline-block;margin:3px 12px 3px 0" }, i, " " + label); };
    out.append(el("section", {}, html("h2", "My numbers <span>saved in this browser only; the plan below uses them</span>"),
      el("div", {}, (() => { const i = el("input", { type: "date", value: P.day1 }); i.onchange = () => { P.day1 = i.value || D.day1; saveP(); draw(); }; return el("label", { style: "display:inline-block;margin:3px 12px 3px 0" }, "Server day 1 ", i, ` (today is day ${today()})`); })(), num(P, "level", "Player level"), chk("fruit2", "Fruit Tree 2 built (opens chest + crystal shop)")),
      el("div", { style: "display:flex;flex-wrap:wrap;gap:4px;align-items:center" }, el("small", {}, "Quick fill, today is the first day of:"), ...REG.map(r => { const b = el("button", { class: "chip" }, `${r.name} (day ${r.day})`); b.onclick = () => { const n = new Date(); P.day1 = new Date(Date.UTC(n.getFullYear(), n.getMonth(), n.getDate()) - (r.day - 1) * 864e5).toISOString().slice(0, 10); saveP(); draw(); }; return b; })),
      html("p", "<b>Arena</b>"), el("div", {}, num(P, "arenaRank", "Rank"), num(P, "fightsPerDay", "Fights a day"), num(P, "winPct", "Win %"), num(P, "defenceWins", "Defence wins a day")),
      html("p", "<b>Guild and shops</b>"), el("div", {}, num(P, "donations", "Donations a day (1-5)"), num(P, "guildShopLevel", "Guild Shop building level"), num(P, "guildReserve", "Guild Tokens kept back a week for farming"), chk("vault", "Vault shop open (Vendor Booth): Dawnium buys trinkets"), chk("useUniversal", "Use a Universal pack for Kels (assumed to work)")),
      html("p", "<b>What I hold now</b>"), el("div", {}, num(P.stock, "tokens", "Arena Tokens"), num(P.stock, "guildTokens", "Guild Tokens"), num(P.stock, "crystals", "Summon Crystals"), num(P.stock, "trinkets", "Bond Trinkets"), num(P.stock, "dawnium", "Dawnium"), num(P.stock, "kelsShards", "Kels shards")),
      html("p", "<b>Goals in order</b> (Kels by Arena first, then the best Legendary, then Mythic for your class; tick what you want)"),
      el("div", {}, goalOrder().map(g => { const i = el("input", { type: "checkbox" }); i.checked = P.goals.includes(g); i.onchange = () => { P.goals = goalOrder().filter(x => x === g ? i.checked : P.goals.includes(x)); saveP(); draw(); }; return el("label", { style: "display:inline-block;margin:3px 12px 3px 0" }, i, " " + g + (OWN.has(g) ? " (owned)" : "")); })),
      el("div", {}, el("small", { style: "color:var(--dim)" }, "Pets you own: right-click a card in the Tier list. Class: use the class chips on the Tier list.")),
      html("p", ""), (() => { const row = el("div", {}); const ta = el("textarea", { rows: 3, style: "width:100%", placeholder: "Profile JSON: copy it out, or paste one and press Load" }); const b1 = el("button", { class: "chip" }, "Show my profile JSON"); b1.onclick = () => { ta.value = JSON.stringify(Object.assign({}, P, { owned: [...OWN] }), null, 1); };
        const b2 = el("button", { class: "chip" }, "Load pasted JSON"); b2.onclick = () => { try { const o = JSON.parse(ta.value); Object.assign(P, o); P.stock = Object.assign({}, DEF.stock, P.stock); (o.owned || []).forEach(n => OWN.add(n)); saveP(); saveOwn(); draw(); } catch (e) { ta.value = "Not valid JSON: " + e.message; } }; row.append(b1, b2, ta); return row; })()));
    out.append(feedSection());
    out.append(potentialSection());
    const E = D.econ, R = makePlan(Object.assign({}, P, { owned: [...OWN], goals: P.goals, day: today(), fmtDay }), E, PETS, AV);
    const inc = R.income;
    out.append(html("section", `<h2>Your income, one wallet per currency <span>from your numbers and the tables ${ver("T")}</span></h2><table class=t><tr><th>Currency<th class=n>A week<th>Comes from<th>Spent in
<tr><td>Arena Token<td class=n>${Math.round(inc.arenaTokens).toLocaleString()}<td>fights ${Math.round(inc.parts.fights)}, defence ${inc.parts.defence}, daily ranking ${inc.parts.ranking}, season end ${inc.parts.season}<td>Arena shop only
<tr><td>Guild Token<td class=n>${inc.guildTokens.toLocaleString()}<td>${P.donations} donation${P.donations > 1 ? "s" : ""} a day, 300 each<td>Guild shop only
<tr><td>Dawnium<td class=n>${Math.round(inc.dawniumIn - inc.dawniumOut)}<td>daily ranking +${Math.round(inc.dawniumIn)}, donations -${inc.dawniumOut}<td>Vault shop, donations, extra Arena fights
<tr><td>Summon Crystal<td class=n>from chest pulls only<td>about ${(E.chest.crystal * 100).toFixed(1)}% per pull<td>Pet shop</table>${R.gate ? "" : `<p><b>The chest and Pet shop are still closed: ${P.level < 50 ? "reach player level 50" : "build Fruit Tree 2"}.</b> Bond Trinkets pile up until then.</p>`}
<p>Guild shop Bond Trinket stock a week at Shop building level ${P.guildShopLevel}: <b>${R.guildStock}</b> at ${E.shops.guild.trinket.price} Guild Tokens each. Vault: the daily offer is one random item of three (Stellatie, badge, Bond Trinket), so about ${(7 * E.shops.vault.trinket.chance_per_day).toFixed(1)} trinkets a week at ${E.shops.vault.trinket.price} Dawnium. Arena shop trinkets cost ${E.shops.arena.trinket.price} Arena Tokens (stock ${E.shops.arena.trinket.stock}), so spend Arena Tokens on Kels packs first.</p>`));
    if (!R.weeks.length) { out.append(html("p", "Nothing left to plan: every goal is owned or no goal is ticked.")); return; }
    const w1 = R.weeks[0], li = (a) => a.length ? a.join("<br>") : "-";
    out.append(html("section", `<h2>This week</h2><ol>${w1.todo.map(x => `<li>${x}</li>`).join("")}${[["Guild shop", w1.guild], ["Vault shop", w1.vault], ["Arena shop", w1.arena], ["Fantomon Chest", w1.chest], ["Pet shop", w1.pet]].filter(x => x[1].length).map(([n, a]) => `<li><b>${n}:</b> ${a.join("; ")}</li>`).join("")}</ol><p><small>Shops restock weekly (the Arena shop and the guild shop; the Vault daily). The plan keeps each currency in its own wallet and never pays one shop with another's currency.</small></p>`));
    out.append(html("section", `<h2>Timeline <span>${R.done ? "all goals reached" : "not all goals reached in 52 weeks"}</span></h2><ul>${R.events.map(e => `<li><b>Week ${e.week}</b>: ${e.text}</li>`).join("") || "<li>No goal reached yet.</li>"}</ul>`));
    const t = el("table", { class: "t" }, html("tr", "<th>Week<th>Guild shop<th>Vault<th>Arena shop<th>Chest<th>Pet shop<th class=n>Arena Tok<th class=n>Guild Tok<th class=n>Dawnium<th class=n>Crystals"));
    for (const r of R.weeks.slice(0, 16)) t.append(html("tr", `<td>${r.week}<td>${li(r.guild)}<td>${li(r.vault)}<td>${li(r.arena)}<td>${li(r.chest)}<td>${li(r.pet)}<td class=n>${r.tokens.toLocaleString()}<td class=n>${r.guildTokens.toLocaleString()}<td class=n>${r.dawnium.toLocaleString()}<td class=n>${r.crystals}`));
    out.append(el("section", {}, html("h2", "Week by week, shop by shop <span>balances are after that week's buying</span>"), t));
  }
  function unlocks(out) {
    const t = el("table", { class: "t" }, html("tr", "<th>Region<th>Ranks<th class=n>Earliest day (date)<th class=n>Pet level cap<th>Unlocks around here"));
    const note = { 0: "Lineup slot 2 at player level 40", 1: "Fantomon Chest and Summon Crystal shop at player level 50 (with Fruit Tree 2). Arena after clearing region 1 here. Lineup slot 3 at level 70", 2: "Lineup slot 4 at level 100; Fantomon adult form needs pet level 100", 3: "Fantomon Master (Jiangwang) story at Loong Haven VI starts the adult form; lineup slot 5 at level 120" };
    REG.forEach((r, i) => t.append(html("tr", `<td>${i + 1} &middot; ${r.name}<td>${r.ranks.join(", ")}<td class=n>${r.day} (${fmtDay(r.day)})<td class=n>${r.caps.join(" / ")}<td>${note[i] || ""}`)));
    out.append(el("section", {}, html("h2", `Progression and unlocks <span>${ver("T")} for the gates; dates assume server day 1 = ${P.day1 || D.day1}, set it in My plan ${ver("A")}; today is day ${today()}</span>`), t));
    const av = el("table", { class: "t" }, html("tr", "<th>Fantomon<th>How you get it<th>Earliest<th>Source"));
    av.append(html("tr", "<td>Kels, Arena shard pets<td>Arena shop shards (Arena open since Cinder Ridge region 1)<td>now<td>shop 30"));
    av.append(html("tr", "<td>Zeioletus, Terragon, Sylvaerie, Armopi, Herbote, Kels<td>Fantomon Chest / pet shop 18 crystals<td>player level 50 + Fruit Tree 2<td>shop 7, chest 6003"));
    for (const [n, a] of Object.entries(AV)) av.append(html("tr", `<td>${n}<td>Pet shop, 60 crystals<td>server day ${a.day} (${fmtDay(a.day)})<td>shop 7 group, season condition (days counted from that season's start: ${ver("A")})`));
    av.append(html("tr", "<td>Nyxarchon, Aegiswing<td>Pet shop, 60 crystals<td>no season condition: available once the shop is open<td>shop 7 groups 60001, 60002"));
    out.append(el("section", {}, html("h2", "When each Fantomon can be had"), av));
    out.append(html("section", `<h2>What gates each part of the plan <span>${ver("T")}</span></h2><table class=t>
<tr><th>Part<th>Condition<th>Source
<tr><td>Fantomon screen, main slot<td>none; slot 1 from player level 1<td>FunctionLimit Pet, PetJoinGroup
<tr><td>Lineup slots 2 / 3 / 4 / 5<td>player level 40 / 70 / 100 / 120 (so you have one sub slot now at level 40+)<td>PetJoinGroup
<tr><td><b>Fantomon Chest and Summon Crystal shop</b><td><b>player level 50 and the Fruit Tree 2 home furniture built</b> (it also needs level 50); the chest odds screen opens earlier<td>OpenChest 6003 = conditions 3050 + 1302, Shop 7, furniture 4017
<tr><td>Arena and Arena shop (Kels shards)<td>region 1 of Cinder Ridge cleared<td>FunctionLimit Arena
<tr><td>Guild and guild farms<td>level 15 for the guild; farm and shop depend on Guild Hall level (see notes\farming.md)<td>FunctionLimit Legion
<tr><td>Vault shop (Bond Trinket for Dawnium)<td>Vendor Booth furniture<td>Shop 2, furniture 4013
<tr><td>Adult form<td>pet level 100, the Jiangwang story at Loong Haven VI<td>FunctionLimit PetEvolution, TbPetEvolutionInfo
<tr><td>Pet level cap<td>your rank's level cap: 50 now, 60 at Elite II<td>TbSystemLevelLimitInfo</table>
<p><b>What this means:</b> until you are level 50 the chest and the crystal shop are closed, so <b>Arena shards for Kels are the only buying route right now</b>, and Summon Crystals cannot be spent yet. Level 50 is the Elite I cap, so it comes first, and Elite II raises it to 60 with the next lineup slot at 70.</p>`));
  }
  function keepup(out) {
    out.append(html("section", `<h2>Getting Fantomon <span>what the tables say</span></h2><table class=t>
<tr><th>Source<th>What you get<th>Cost / limit<th>
<tr><td>Fantomon Chest (Fantomon Chest, opened with Bond Trinkets)<td>Per pull: Epic whole Fantomon 6.4%, Legendary whole Fantomon 2.0%, Epic shards (3) 8.0%, Legendary shards (3) 13.3%, blue/purple materials 58.4%, Summon Crystal 12.0%<td>1 Bond Trinket a pull; 10th pull rule; Legendary pool = Zeioletus, Terragon, Sylvaerie, Armopi, Herbote (not Kels, no Mythic) <td>${ver("T")}
<tr><td>Summon Crystal shop (shop 7, weekly)<td>Legendary Fantomon 18 crystals (1 each a week: Zeioletus, Terragon, Sylvaerie, Kels, Armopi, Herbote), Mythic 60 (Nyxarchon, Aegiswing, Pandarial, Prismora, Hexitty), Universal shards, materials<td>weekly stock; refresh cycle verified "Weekly", exact reset time not known<td>${ver("T")}
<tr><td>Arena shop (shop 30, weekly)<td>Kels shards x10 for 7,000 Arena Tokens; Bond Trinket 1,600 tokens<td>2 of each per week<td>${ver("T")}
<tr><td>Events<td>Chomusuke, Luminarch Steed, Brave Duck, Mumpkin shards<td>event shops / gacha<td>${ver("T")}
<tr><td>Battle pass 16 (paid track)<td>level 1-2: random Legendary Fantomon; level 3-6: a random Mythic one from a pool of 2 / 3 / 4 / 5 (Nyxarchon, Aegiswing, Pandarial, Prismora, Hexitty, newest last)<td>advanced pass is bought with money; whether pass 16 is live for you is unknown<td>${ver("T")}</table>`));
    out.append(html("section", `<h2>Income <span>read from the tables; real totals depend on how far you have played</span></h2><table class=t>
<tr><th>Resource<th>Free sources found<th>How much<th>
<tr><td>Summon Crystal<td>Chest pull 12% (4.2% plain odds plus a guaranteed one in 10 pulls), sign-in event rows (3 and 5)<td>about 0.12 per Bond Trinket; every other source found is a paid gift<td>${ver("T")}
<tr><td>Bond Trinket (one-off, whole game)<td>NPC profiles 855, achievements 423, stage rewards 377 (+293 via a reward rule), dialogues 157, guild boss first clears 136, tasks 121, sign-in events 238, 7-day tasks 450, destiny score 2,100 (event), battle pass 132<td>about 2,300 outside pay and event shops, most behind progress you may not have yet<td>${ver("T")}
<tr><td>Bond Trinket (every week)<td>Vault shop 1 a day for 160 Dawnium, Arena shop 2 a week for 1,600 Arena Tokens, guild shop 1-2 a week at 800-1,600 Guild Tokens by shop level, adventure-travel bonus (15%)<td>about 9-12 a week if you spend the currencies; income of those currencies not measured<td>${ver("T")}
<tr><td>Farm materials<td>Guild Garden, Roost, Sheepfold; no stamina or Rolla<td>see notes\\farming.md: 6 / 9 / 12 h plants, 6-24 draws. Plots cost seeds in Guild Tokens (a level 1 plant 640-800), and a tool level needs 40 / 160 / 480 / 1,440 plantings, so tool level 2 alone is about 40 plantings = 26,000-32,000 tokens: far off, ignore tool levels at first<td>${ver("T")}</table>`));
    out.append(html("section", `<h2>Arena Tokens and Guild Tokens <span>how they are earned ${ver("T")}</span></h2><ul>
<li><b>Arena:</b> 5 free challenges a day (more can be bought with Dawnium: 7 buys at 60, 80, 100, 120, 130, 140, 150 in the table, so 12 a day; you thought 5 extra, check in game). Attack win 100, loss 50. A won defence pays 50, capped at 500 a day. The week (season) runs Monday 08:00 to Monday; the shop is weekly.</li>
<li><b>Daily ranking reward</b> (by rank at the daily settle, mailed): ranks 1 / 2-3 / 4-5 / 6-10 / 11-20 / 21-50 / 51-100 / 101-200 / 201-500 / 501-1,000 / 1,001-2,000 / 2,001-5,000 pay 1,600 / 1,440 / 1,280 / 1,120 / 960 / 800 / 720 / 640 / 560 / 480 / 400 / 320 Arena Tokens and 200 / 180 / 160 / 140 / 120 / 100 / 90 / 80 / 70 / 60 / 50 / 40 Dawnium (single-server table; merged servers pay more: x1.1 at 2, up to 1.5x at 16 servers). Nothing is listed below rank 5,000. Season end: 400 tokens + 100 Morningstar at rank 2,001-5,000, up to 2,000 + 500 at rank 1.</li>
<li><b>Your Dawnium budget at rank 50-100:</b> about 630-700 a week from ranking plus the season; donations 2 and 3 cost 70 a day (490 a week) and add 4,200 tokens a week, so they fit.</li>
<li><b>Guild:</b> donation 1 is free, then 20 / 50 / 100 / 200 Dawnium; each pays 300 Guild Tokens and 10 Guild Contribution (item 52). Free only: 2,100 a week. Guild shop sells a Bond Trinket at 400 tokens (needs shop level 3).</li></ul>`));
    out.append(html("section", `<h2>How much, and is it doable? <span>${ver("M")} for the score, ${ver("T")} for costs, income is your own numbers plus the tables</span></h2><table class=t>
<tr><th>Goal<th>Cost in each resource<th>Income to cover it<th>Verdict
<tr><td>First Fantomon (Epic, e.g. Falko)<td>2 Summon Crystals<td>sign-in rows give 3 + 5; chest gives 0.12 per pull<td>Doable in days
<tr><td>Kels (Legendary, top damage per crystal)<td>60 shards = 42,000 Arena Tokens (7,000 per 10, stock 20 shards a week, so 3 weeks at the very least); or 18 crystals<td>You at rank 50-100: 5 fights won = 3,500 a week, daily ranking 720-800 x 7 = 5,040-5,600, season end 900-1,000 (+225-250 Morningstar), so about 9,400-10,100 a week before defence (up to +3,500). Dawnium from ranking 630-700 a week<td>About 4-5 weeks (3 weeks if defence wins fill in). Doable
<tr><td>Terragon or Zeioletus (Legendary)<td>18 crystals (1 per week in the shop) or about 190 chest pulls for a named one<td>about 0.12 crystal per pull, so 150 pulls for 18 crystals. Pulls cost Bond Trinkets: Arena 2 a week (3,200 tokens), guild 400 tokens each, Vault 1 a day for 160 Dawnium<td>About 3-5 months with the free trinkets. Slow but possible
<tr><td>Mythic (Hexitty, Nyxarchon)<td>60 crystals, or the paid battle pass (a random Mythic one at advanced levels 3-6 of pass 16)<td>no free crystal source beyond the chest: about 500 pulls<td>Not realistic free to play for now
<tr><td>Level 50 on the main Fantomon<td>154,570 Fantomon EXP in total (assumed cumulative table) = 3,091 Basic Treats at 50 EXP<td>Cart about 240 treats a day from character level 45 (base rate), plots 3,300-28,800 EXP per plant, stage clears 10 treats each<td>About 2 weeks of the Cart alone; doable
<tr><td>Skill colour Epic to Legendary (Kels, Terragon...)<td>90 more of that Fantomon's own shards (CostPetPiece, charged once is assumed); to Mythic 210 more<td>same shard sources as above; Universal shards substitute<td>Kels: another 63,000 tokens, about 6-7 weeks (stock allows 4.5), so about 10-11 weeks in total from now to a Legendary-skill Kels; Mythic skill not soon
<tr><td>Aptitude tree page 1<td>about 570 blue-equivalent materials of your pet's family<td>Level 3 plot gives 82 blue-eq. for 4,200 Guild Tokens: 7 plots = 29,400 tokens; level 1 plots 7.8 per 800 tokens<td>Only page 1 is realistic: about 14 weeks of all free guild tokens. Full tree (49,054) is not
</table><p>Arena token income depends on your rank, which I cannot read from the tables; tell me your Arena rank and how many fights you win and I will redo the weekly numbers.</p>`));
    const fr = 0.0196 + 0.1327 * 3 / 60;
    out.append(html("section", `<h2>What a free player can reach <span>${ver("M")}</span></h2><ul>
<li><b>First Fantomon:</b> about 2 Summon Crystals buys 30 Universal Epic shards (Falko, Boaro or Mandragora). Weak, but it fills the slot and its stats help.</li>
<li><b>Chest only:</b> one random Legendary-pool Fantomon (value of whole drops and shards) about every ${Math.round(1 / fr)} pulls, so about ${Math.round(5 / fr)} pulls for a <i>specific</i> one such as Terragon or Zeioletus. A Legendary one is guaranteed within 80 pulls by the table's minimum-gap setting. ${ver("T")}</li>
<li><b>Crystals from the chest:</b> about 0.12 per pull, so 18 crystals (any Legendary one, Kels included) is about 150 pulls, a Mythic one (60 crystals) about 500 pulls. Mix: pull for shards and spend the crystals that come with them.</li>
<li><b>Kels by Arena:</b> 60 shards = 3 weeks of the 2-a-week stock (42,000 tokens). Check how many Arena Tokens you earn a week.</li>
<li>Mythic Fantomon (Hexitty, Nyxarchon, Aegiswing, Pandarial, Prismora) are the top of the list for most classes, but with no free crystal source in the tables they are a spender's tier; a free player gets one only after hundreds of pulls.</li></ul>
<p>Not found in the tables: whether a duplicate whole Fantomon turns into shards, the daily summon limit, the Prayer Points (Fantomon Prayer Pts) reward ladder. Those would change the pull maths. ${ver("A")}</p>`));
  }

  // ------------------------------------------------------------ feeding plan (aptitude tree order per Fantomon and class)
  const STAT = { Attack: "Attack", Defence: "Defence", MaxHp: "Max HP", Speed: "Speed", DmgAddPercent: "Damage dealt %", CritRatePercent: "Crit rate", BlockAvoidPercent: "Block avoid", DmgReducePercent: "Damage taken %", CritAvoidPercent: "Crit avoid", BlockPercent: "Block" };
  const MAT = { 1540: "wool", 1550: "egg", 1530: "essence" };
  function feedPlan(out) {
    const C = cur(), I = C.invest, usable = PETS.filter(p => p.abil);
    if (!fpet || !usable.some(p => p.name === fpet)) fpet = (usable.find(p => OWN.has(p.name)) || usable.find(p => p.name === "Nyxarchon") || usable[0]).name;
    const pet = usable.find(p => p.name === fpet), a = pet.abil, typ = aptType(pet), q = POT_Q[pet.quality], steps = I.apt_plan[typ][q], nodes = M.apt_nodes[a];
    const same = usable.filter(p => p.abil === a).map(p => p.name).join(", "), mid = M.apt_material[a][0], S = I.aptitude_type[typ][q];
    const sec = el("section", {}, html("h2", `Feeding: ${pet.name} for ${NAME[cls]} ${matIcon(mid)} <span>${ver("M")} points, ${ver("T")} costs, Elite I numbers</span>`));
    const sel = el("select", {}, usable.map(p => { const o = el("option", { value: p.name }, `${p.name} (${p.quality})`); if (p.name === fpet) o.selected = true; return o; }));
    sel.onchange = () => { fpet = sel.value; draw(); };
    sec.append(el("div", { class: "ctl" }, el("span", {}, "Fantomon"), sel));
    sec.append(html("p", `Eats ${matIcon(mid)} ${MATNAME[mid]}; costs are in blue ${MATNAME[mid]} (one purple or orange step = 4 blue). Same tree for: ${same}. Pages 1 and 2 are open at Elite I: ${S.total.toLocaleString()} in all.`));
    const t = el("table", { class: "t" }, html("tr", `<th>Spent ${matIcon(mid)}<th class=n>Main slot points<th class=n>Sub slot points<th class=n>Gain per 100 (main)`));
    const bud = [0, 250, 500, 1000, 2000, S.total], m = S.score["1.0"]["0"], sb = S.score["0.5"]["0"];
    bud.forEach((B, i) => { const g = i ? 100 * (m[B] - m[bud[i - 1]]) / (B - bud[i - 1]) : 0; t.append(html("tr", `<td>${B.toLocaleString()}<td class=n>${m[B].toFixed(1)}<td class=n>${sb[B].toFixed(1)}<td class=n>${i ? g.toFixed(1) : "-"}`)); });
    sec.append(t);
    const d = el("details", {}, html("summary", `Node by node order (${steps.length} steps)`));
    const nt = el("table", { class: "t" }, html("tr", "<th class=n>Step<th>Stat<th>Needs first<th>Levels<th class=n>Total spent<th class=n>Points after"));
    steps.forEach((st, i) => { const [n, from, to, cum, sc] = st, info = nodes[n] || ["", 1, []]; nt.append(html("tr", `<td class=n>${i + 1}<td>${STAT[info[0]] || info[0]} (#${n}, page ${info[1]})<td>${info[2].length ? info[2].map(x => "#" + x).join(", ") : "start"}<td>${from} &rarr; ${to}<td class=n>${cum.toLocaleString()}<td class=n>${sc.toFixed(1)}`)); });
    d.append(nt, html("p", `<small>Best gain per cost first for a ${NAME[cls]}, never breaking the rule that a node needs every node before it at level 10. Node numbers are the table's. Not checked in game. ${ver("A")}</small>`));
    sec.append(d);
    out.append(sec);
  }
  // ------------------------------------------------------------ chrome
  const ctl = document.getElementById("controls"), out = document.getElementById("out");
  function draw() {
    ctl.replaceChildren();
    const chip = (label, on, fn, extra) => { const b = el("button", { class: "chip", "aria-pressed": String(on) }); b.innerHTML = label; b.onclick = fn; return b; };
    ctl.append(el("div", { class: "views" }, [["tiers", "Tier list"], ["lineup", "Lineup"], ["plan", "My plan"], ["unlocks", "Progress"], ["invest", "Invest"], ["feed", "Feeding plan"], ["keepup", "Keep up"]].map(([k, l]) => { const b = el("button", { "aria-pressed": String(k === view) }, l); b.onclick = () => { view = k; draw(); }; return b; })));
    if (view === "tiers" || view === "invest" || view === "lineup" || view === "feed" || view === "plan") {
      const ft = view === "tiers" || view === "lineup";
      ctl.append(el("div", { class: "ctl" }, el("span", {}, "Region"), el("div", { class: "bar" }, REG.map((r, i) => chip(`${i + 1} &middot; ${r.name} <small style="opacity:.6">pet lv ${r.caps[2]}</small>`, i === region, () => { region = i; if (!REG[i].classes[cls]) cls = Object.keys(REG[i].classes)[0]; draw(); })))));
      ctl.append(el("div", { class: "ctl" }, el("span", {}, "Class"), el("div", { class: "bar" }, Object.entries(REG[region].classes).map(([k, l]) => chip(`<img src="${IC.cls[k]}" height="16" style="vertical-align:-3px"> ${l}`, k === cls, () => { cls = k; draw(); })))));
      if (ft || view === "plan") ctl.append(el("div", { class: "ctl" }, el("span", {}, "Skill colour"), el("div", { class: "bar" }, [chip("Every colour", every, () => { every = true; draw(); })].concat(COLLABEL.map((l, i) => chip(l, !every && i === colour, () => { every = false; colour = i; draw(); }))))));
      const RL = (M.by_region[region] || {})[cls];
      if (view === "tiers") ctl.append(el("div", { class: "ctl" }, el("span", {}, "Show"), el("div", { class: "bar" }, [chip("Everything", !mineOnly, () => { mineOnly = false; draw(); }), chip(`Only mine (${OWN.size})`, mineOnly, () => { mineOnly = true; draw(); }), el("small", { style: "color:var(--dim);align-self:center;margin-left:8px" }, "Right-click (long-press) a card to mark it owned.")])));
    }
    out.replaceChildren();
    ({ tiers, invest, keepup, plan, unlocks, lineup: lineupView, feed: feedPlan })[view](out);
  }
  document.getElementById("how").append(html("div", `<p><b>Verified markers:</b> ${ver("T")} read from the game tables; ${ver("M")} output of the battle model; ${ver("A")} assumed.</p>
<p><b>Model:</b> the same fight model as the relic page (scripts\\battle_sim.py) with your Elite I, level 45 character per class, against each island's region bosses (the Invest, Feeding and My plan tabs use the Elite I baseline: Golem, Geocrusher), run once without a Fantomon and once with each. Only the main slot's assist skill fires (one per fight). The pet's stat share is added because your panel has no pet yet.</p>
<p><b>Assumptions:</b> Fantomon level 50, the cap at Elite I (TbSystemLevelLimitInfo); the skill's value is read at the pet level (client code, PT047e), each rank's own table; the first rank of the skill's colour; bosses are "large" if they have a Resilience bar; the pet is not hit. Tier = share of the best Fantomon's score for that class (S 75%+, A 50%+, B 25%+).</p>
<p><b>Not modelled:</b> synchro (potential) and resonance levels, materialization (adult form, level 100), Mandragora and Prismora beyond their stats (they need a support kit and a team: team mode is coming), Terragon hitting several targets, Purity, Mandragora's summon. Grid fights, PvP and the partner party are left out. Guardian Angel and Clear Heart are modelled as one lethal-hit save; skill numbers are read from the tables and not checked in the game.</p>`));
  draw();
}
