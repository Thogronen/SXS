Summon animation test. Run in a copy of this folder at %TEMP%\kick (npm i first): ex.py (rig + moves), `node t2.mjs p` (texture list), tex.py, orb.py (orb glows), stage.py (tree and ground), demo.mjs (frames in fr\).
Pet summon in game: one = home/pugilism_lianxu_01..04 in turn, ten = home/pugilism_06, waiting = home/pugilism_07. The plain tree kick is home/kick_01.
Orbs: Eff_Ui_PhantomBeast_* in blue (quality 1-2), purple (3), orange (4-5): Landing, BurstOpen, Quality, Absorb.
Ours, not from the game: tree sway, fall timing and where orbs land.

The real summon scene (22 Dec): PetGachaPanel prefab, BgPanel1 > PetGachaSubPanel. sc1.py lists it, sc2.py/sc3.py read the clips, sc4.py the landing delays.
From the game: background ImgBg_PetsDrawCards, hero at (-99,-97) standing on the big root, ten landing spots and delays, tree shake (one: 1x; ten: 3x), impact at .23/.48/.8 s, pets open last with a shake (0.3 s apart), zoom for ten (game 1.22x, ours 1.1x so everything stays in view), a single fills a free spot until ten are full.
Ours: fall time .5 s, background scale (assumes a 1080-wide interface), how glows are drawn, night tint.
bake.mjs -> hero sheet, sheet.py -> sprites\summon_*.{webp,jpg} + summon.json, used by kick.js (Summon tab in p_pets3.py).

Prizes (22 Dec): the game shows them with its normal item icon (ItemIcon, ItemIconPetPiece prefabs): rarity disc + picture, shards cut by ImgMask_Piece with the ImgMask_PieceTop frame. sheet.py builds them. For a ten the game fades its top and bottom menus out and zooms in (PetGachaPanel_TenGacha). The floating of the prizes is ours.

A hundred (22 Dec): PetGachaResultPerformer.PlayHundredShow. Same moves and zoom as ten; the 60 best of the 100 fall over 1.8 s at random points in DropRange (8-point shape, AREA in kick.js), no orbs, then PetGachaResultPanel opens. Ours: even spacing so prizes don't touch, lower edge cut at -431 for the buttons, first one falls with the first hit.
Ours differs on purpose (user, 22 Dec): results never open by themselves. Prizes rest 2.2 s, then all fly into the Results button (collect() in kick.js), which pulses when the last one lands.
