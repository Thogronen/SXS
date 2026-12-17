// Pet planner engine: pure functions, no page code. Profile P in, week-by-week plan out.
// Each currency is its own wallet and each shop only takes its own currency:
//   Arena Token -> Arena shop | Guild Token -> Guild shop | Dawnium -> Vault shop (and guild donations 2-5) | Summon Crystal -> Pet shop.
// P: level, fruit2, arenaRank, fightsPerDay, winPct, defenceWins, donations(1-5/day), guildShopLevel, guildReserve (Guild Tokens kept for farming each week),
//    vault (bool), useUniversal, stock {tokens, guildTokens, dawnium, crystals, trinkets, kelsShards}, owned [], goals [].
function bucket(rows, rank) { return rows.find(r => rank <= r[0]) || [0, 0, 0]; }
function stockAt(table, lvl) { let s = 0; for (const [l, t] of table) if (lvl >= l) s = t; return s; }
function weeklyIncome(P, E) {
  const win = P.winPct / 100, fights = P.fightsPerDay * 7;
  const fightTokens = fights * (win * E.arena_win + (1 - win) * E.arena_loss);
  const defence = Math.min(P.defenceWins * E.arena_defend, E.arena_defend_cap) * 7;
  const [, dTok, dDaw] = bucket(E.arena_daily, P.arenaRank), [, sTok] = bucket(E.arena_season, P.arenaRank);
  const don = E.donate.filter(d => d[0] <= P.donations);
  return {
    arenaTokens: fightTokens + defence + dTok * 7 + sTok,
    guildTokens: don.reduce((a, d) => a + d[2], 0) * 7,
    dawniumIn: dDaw * 7, dawniumOut: don.reduce((a, d) => a + d[1], 0) * 7,
    parts: { fights: fightTokens, defence, ranking: dTok * 7, season: sTok }
  };
}
function makePlan(P, E, pets, avail) {
  avail = avail || {};
  const inc = weeklyIncome(P, E), gate = P.level >= 50 && P.fruit2, ch = E.chest, SH = E.shops, sh = E.shop;
  const by = Object.fromEntries(pets.map(p => [p.name, p]));
  const owned = new Set(P.owned), st = Object.assign({ tokens: 0, guildTokens: 0, dawnium: 0, crystals: 0, trinkets: 0, kelsShards: 0 }, P.stock);
  const shardEq = {}, weeks = [], events = [];
  const guildStock = stockAt(SH.guild.trinket.stock_by_level, P.guildShopLevel);
  let universalBought = false, w = 0;
  const poolOf = (p) => p.quality === "Legendary" && !["Kels", "Brave Duck", "Mumpkin"].includes(p.name) && !p.event;
  const need = (n) => E.merge[by[n].quality];
  while (w < 52 && P.goals.some(g => !owned.has(g))) {
    w++;
    st.tokens += inc.arenaTokens; st.guildTokens += inc.guildTokens; st.dawnium += inc.dawniumIn - inc.dawniumOut;
    const row = { week: w, arena: [], guild: [], vault: [], pet: [], chest: [], todo: [] };
    row.todo.push(`Arena: ${P.fightsPerDay} fights a day, ${P.defenceWins} defence wins, claim the daily ranking mail`);
    row.todo.push(`Guild: donate ${P.donations} times a day (+${inc.guildTokens} Guild Tokens, costs ${inc.dawniumOut} Dawnium a week)`);
    // Guild shop (Guild Tokens): Bond Trinkets, after keeping the farm reserve
    const sp = SH.guild.trinket.price;
    const gk = Math.max(0, Math.min(guildStock, Math.floor((st.guildTokens - (P.guildReserve || 0)) / sp)));
    if (gk > 0) { st.guildTokens -= gk * sp; st.trinkets += gk; row.guild.push(`${gk} Bond Trinket${gk > 1 ? "s" : ""} (${gk * sp} Guild Tokens)`); }
    // Vault shop (Dawnium, daily, one random item of three): expected trinkets
    if (P.vault) {
      const vp = SH.vault.trinket.price, expected = 7 * SH.vault.trinket.chance_per_day, k = Math.min(expected, Math.max(0, st.dawnium / vp));
      if (k > 0.05) { st.dawnium -= k * vp; st.trinkets += k; row.vault.push(`about ${k.toFixed(1)} Bond Trinkets (${Math.round(k * vp)} Dawnium; the daily offer is 1 of 3 items)`); }
    }
    // Arena shop (Arena Tokens): Kels shards first
    const wantKels = P.goals.includes("Kels") && !owned.has("Kels");
    if (wantKels) {
      const K = SH.arena.kels;
      if (gate && !universalBought && P.useUniversal && st.crystals >= sh.universal_legendary[0]) {
        st.crystals -= sh.universal_legendary[0]; st.kelsShards += sh.universal_legendary[1]; universalBought = true;
        row.pet.push(`1 Universal Legendary pack (${sh.universal_legendary[0]} crystals, ${sh.universal_legendary[1]} shards; assumed to count for Kels)`);
      }
      const k = Math.max(0, Math.min(K.stock, Math.floor(st.tokens / K.price), Math.ceil((60 - st.kelsShards) / K.shards)));
      if (k > 0) { st.tokens -= k * K.price; st.kelsShards += k * K.shards; row.arena.push(`${k} Kels pack${k > 1 ? "s" : ""} (${k * K.shards} shards, ${k * K.price} Arena Tokens)`); }
      if (st.kelsShards >= 60) { owned.add("Kels"); events.push({ week: w, text: "Kels is yours: merge 60 shards" }); row.todo.push("Merge Kels (60 shards)"); }
    }
    // Leftover Arena Tokens: Bond Trinkets (1600 each, stock 2) once Kels is covered
    const T = SH.arena.trinket, ak = Math.max(0, Math.min(T.stock, Math.floor(st.tokens / T.price)));
    if (ak > 0 && (!wantKels || owned.has("Kels"))) { st.tokens -= ak * T.price; st.trinkets += ak; row.arena.push(`${ak} Bond Trinket${ak > 1 ? "s" : ""} (${ak * T.price} Arena Tokens)`); }
    // Fantomon Chest (Bond Trinkets): opens with level 50 + Fruit Tree 2
    if (gate && st.trinkets >= 1) {
      const pulls = Math.floor(st.trinkets); st.trinkets -= pulls;
      st.crystals += pulls * ch.crystal;
      const eq = pulls * (ch.pet_legendary * 60 + ch.shard_legendary * 3) / ch.legendary_pool;
      pets.filter(poolOf).forEach(p => shardEq[p.name] = (shardEq[p.name] || 0) + eq);
      row.chest.push(`Open the chest ${pulls} times (about ${(pulls * ch.crystal).toFixed(1)} crystals back)`);
    }
    // Pet shop (Summon Crystals) for the other goals
    for (const g of P.goals) {
      if (g === "Kels" || owned.has(g) || !by[g]) continue;
      const p = by[g], price = p.quality === "Mythic" ? sh.mythic : sh.legendary;
      if (avail[g] && (P.day || 0) + 7 * w < avail[g].day) { if (!events.some(e => e.text.startsWith(g + " not"))) events.push({ week: w, text: `${g} not in the shop until server day ${avail[g].day} (${P.fmtDay ? P.fmtDay(avail[g].day) : ""})` }); continue; }
      if (gate && p.quality !== "Epic" && st.crystals >= price) { st.crystals -= price; owned.add(g); events.push({ week: w, text: `${g}: bought for ${price} crystals` }); row.pet.push(`${g} for ${price} crystals`); }
      else if (gate && (shardEq[g] || 0) >= need(g)) { owned.add(g); events.push({ week: w, text: `${g}: merged from chest shards` }); row.chest.push(`Merge ${g} from chest shards`); }
    }
    Object.assign(row, { tokens: Math.round(st.tokens), guildTokens: Math.round(st.guildTokens), dawnium: Math.round(st.dawnium), crystals: +st.crystals.toFixed(1), trinkets: +st.trinkets.toFixed(1) });
    weeks.push(row);
  }
  return { income: inc, gate, guildStock, weeks, events, done: P.goals.every(g => owned.has(g)) };
}
