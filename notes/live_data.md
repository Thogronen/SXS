# Reading live game data on the user's own account (desk study, 2026-12-21)

Scope: desk study only. Source: decompiled client (`decompiled\src_Console`, `src_Assembly-CSharp`), the pulled APK files in `apk_pull` (file names, native library strings, IL2CPP metadata strings), and the Google Play listing. No traffic was captured, no process was attached, no server was contacted by the game tooling. CLAUDE.md was not changed.

Tags: **[code]** = seen in decompiled C#; **[apk]** = seen in APK file names or metadata/library strings (documented, not run); **[assumed]** = reasoning, unverified.

## 1. What the client does

### Transport and format
- The game talks to its server through `GodNetClient` (`INetwork`, `GodNetwork`). That DLL is NOT in the decompiled folders (only referenced in the csproj), so its wire format is not read. [code]
- Transport choices: native libraries `libasio_kcp_client.so` (KCP over UDP), `libasio_quic_client.so` (QUIC, carries OpenSSL/TLS 1.3 code) and `libasio_tcp_client.so` (TCP). Metadata strings `AUTO_KCP_TCP`, `AUTO_QUIC_TCP`, `AaaEnableUdp`, `PlayerEnableUdp`, `ConnectWithQos`, `DpMode` (settings page lets the player switch DpMode 0 <-> 3, `NetworkModeSettings.cs`). So the client tries UDP-based links first and falls back to TCP. [code + apk]
- Not plain HTTP/WebSocket for gameplay. HTTP (`UnityWebRequest`) is only used for ancillary things (web views, assets, logging). [code]
- Message bodies are MessagePack objects (`[MessagePackObject]`, `[Key(n)]`, an opcode per class via `GetOpCode()`), requests go through `INetwork.RPC(handle, reqType, req)`. [code]
- Encryption/compression of the link: metadata contains `ActivateEncryptionAsync`, `AllowNoEncryption`, `AESKey`, `FailedTLSHandshake`, Brotli encoder/decoder. So the link is probably encrypted (AES key negotiated after a handshake, or TLS inside QUIC) and may be Brotli-compressed. Exact scheme unknown. [apk, assumed]
- Login goes through an "AAA" service (account/auth gateway), then `DoEnterGame` to the player node. Account providers named in error codes: Joybox, Leiting. Play Store publisher is BOLTRAY GAMES (package `com.zjcs.android.us`). [code + apk + Play listing]
- `libjoyboxencrypt.so` (AES/DES helpers) is the account SDK's, used for login strings (`EnctryptUtil` in `Common`), not shown to carry the game stream. [apk]

### Map entities (gather nodes, respawn)
- Static placement of every entity is in the client's own config (`MapRegionEntityInfoManager`, `MapWorldLoEntityInfoWrap`, already exported by this project to `data\entities`). The client already knows WHERE every node is. [code]
- Dynamic state arrives as ECS messages: `MapEntityAddMsg` (opcode 5002, carries an `EcEntity` plus `LoEntityId`), `MapEntityRemoveMsg` (5003), `MapPlayerUpdateMsg` (5001), world-stage state `MapEntityComponentDataWorldStage.State` (11605), lock state (12210), harvest request `MapWorldEntityPeriodicityInteractiveRequest` (5748). A taken node should show as a Remove (and later Add) message, or a State change. [code]
- The client only holds entities inside the view range: `MapViewRangeEntityManager` plus `GameSettings.MapViewRangeExtraSize`, and `GridVisibility*` components. Whether the server also streams distant nodes is not visible in the client code; the structure suggests the server sends what is near/visible. So a passive listener would see only nodes the player has been near (and only while on that map). [code for client side; server side assumed]
- Respawn timing (`MapAreaInfo.GetIntervalS`, `MapEntityRefreshType` Parallel/Sequential with random fluctuation) is only referenced in the shared table class; it is not used by the client views, so the server owns it. The respawn timer is server-side and probably random within a range. Observing Remove/Add times over many nodes would measure it. [code + assumed]
- Whether another player taking a node is visible to you depends on whether the gather nodes are shared (public map instance) or per player. `MapWorldAloneInfo` exists for private instances. Not resolved here. [assumed]
- Bag: `PlayerBagUpdateMsg` (3012, Index and Count) pushes item count changes; the full bag arrives at login (`PlayerEnterGameServerMsg`). [code]

### Local files and caches
- Almost nothing is written locally. Found: `persistentDataPath/FightRecord/`, `/ActiveSaveRecordDir/` (battle records), `/Photo/`. `LoginData` (LiteDB) stores last account name and password for debug login only. Only 2 files use PlayerPrefs. No local DB with inventory or map state was found. [code]
- Logs: ZLogger goes to the Unity log; a log uploader (`libsls_producer.so`, `CompressAndUploadFilesAsync`) and CrashSight send logs to the publisher. No evidence the local log holds inventory. [code + apk]
- So the game's own files will not give node or bag state. Conclusion for "local files/logs": dead end (except battle records). [code]

### Anti-cheat and integrity [apk]
- `libNetHTProtect.so` (NetEase "HTProtect", Java class `com.netease.htprotect`), `libhtpcrash*.so` (its crash module), `libgpdeku.so` + `split_gpdeku` (a packer/hardening layer), `libjoyboxencrypt.so`, `libxt4.0.0_*.so` in `assets/motion` (unknown, probably motion/anti-tamper SDK), CrashSight (Tencent crash reporting), `libvkquality`, Alibaba network diagnosis, Qiyu customer service. HTProtect is a commercial mobile anti-cheat: it normally detects root, emulators, hooking (Frida/Xposed), memory editors and modified clients, and reports to the server. What it reports and how the server reacts is not visible. [apk; behaviour assumed]
- Server side: `AccountAbnormal*` data, a ban error (`AAA_PLAYER_BAN`), player reporting (`ReportIllegalReason.FakeOrCheat`), and `libhtpcrash` imply accounts are flagged and can be banned. [code]
- No certificate pinning code was found in the C# (no `CertificateHandler`/validation callbacks). The QUIC/TLS stack is native, so pinning there is [assumed unknown].

## 2. Methods, least to most invasive

| # | Method | Shows | Phone / PC | What the player does | Account risk | Shippable to others? |
|---|---|---|---|---|---|---|
| 1 | Screenshots / screen recording + OCR (local) | What the player looks at: bag counts, map nodes on the minimap (taken nodes look different), timers | Both (PC emulator or phone) | Take screenshots or let the tool read a screen capture | None: normal use; reads pixels only. Third-party overlays that read the screen are widely tolerated, but unconfirmed here | Yes. Safest. Weak: only what is on screen, manual, but the user said not enough |
| 2 | Game's own local files/logs | Battle records, photos. NOT bag or nodes | Phone (needs file access), emulator easy | Copy a folder | None | Little value |
| 3 | Official or public API / export | None found. No web API in the client for player data; no public export known. Forum/wiki not checked for one | n/a | n/a | n/a | n/a |
| 4 | Passive capture of the player's own traffic at the network layer (PC router/Wi-Fi hotspot, or VPN-style local app on phone: PCAPdroid, mitm tooling) | Everything the client receives: bag, entity add/remove with timestamps | Phone and PC emulator both. Phone: a local VPN capture app needs no root. PC: capture on the emulator's adapter | Install a capture app, play normally, send the file to the tool (or tool watches live) | Low to medium. Does not touch the game process, so anti-cheat (HTProtect, process-level) does not see it. Network-side the server sees ordinary traffic. A user-installed CA proxy that breaks TLS may be detected, if the game checks. Hard part: UDP/KCP/QUIC with an unknown (possibly app-layer-encrypted) format. If the key is negotiated at runtime and not exposed, passive capture cannot decrypt it; you would need method 5 for the key. [assumed] | Only as a documented, read-only tool, and only if payload is decryptable without extracting keys from the game. Shipping something that decrypts the game protocol is the sort of thing publishers' terms usually forbid |
| 5 | Reading process memory (own device) | Decoded state as the game holds it (bag, entities), no wire-format work | Emulator on PC: relatively easy (external process read). Phone: needs root or a debugger; far harder and more detectable | Run a memory reader beside an emulator | Highest. HTProtect-class anti-cheat targets exactly memory readers, hooks and emulators; detection can lead to bans, and a ban hits the account the user cares about. [assumed from library type] | Not recommended for distribution: unsafe for other players, and an arms race with each game update (IL2CPP offsets change) |
| 6 | Hooking / modifying the client (Frida, patched APK) | Anything | Phone with root, or emulator | n/a | Very high, and counts as modifying the client | Never |

Terms of Service: I could not read them. The Play listing shows publisher BOLTRAY GAMES and links only to Google's own policy pages; the subagent could not reach the official site and search was blocked. [not accessed] Typical mobile ToS forbid third-party tools that modify, hook or automate the game, and often reverse engineering and packet interception; whether this game's ToS names read-only capture is unknown. The user should read the in-game "Terms of Service" page (settings, account) and quote the clauses about "third-party software" and "data" before any capture is approved.

## 3. Recommendation

Design: keep the planner as is, and add an optional "import" that takes a data file, never touching the game. Order of effort:

1. **Measure first with screenshots (no risk)**: use the minimap or map screenshot already planned (OCR/colour check) to read which nodes are taken. This has no account risk and can ship to anyone. It is the only fully safe shippable path.
2. **Then, one low-risk experiment on traffic (needs user's approval for this specific method)**: a passive, read-only capture of the user's own session on an emulator or phone, ~10 minutes standing near a small group of gather nodes, harvesting a few and waiting for one respawn. Purpose is only to answer: (a) is the stream readable (unencrypted or decryptable without touching the game)? (b) do remove/add events and the bag message appear, with timestamps? (c) are distant nodes sent? Success criterion: see opcode 5003/5002 and 3012 patterns (MessagePack `[Key]` arrays) in the bytes, or confirm the stream is opaque and stop. No game process is touched; no keys extracted; stop if the capture needs breaking TLS with an installed CA.
3. **Do not use memory reading or hooks** for the product. If the experiment shows the stream is opaque, the realistic fallback is better screenshot reading, not escalating to memory.

What could be shipped safely to other players: the screenshot/OCR import and the planner (pure local file reading). A network-capture or memory tool would put every user's account at risk and tie the project to a protocol that changes with game updates; ship that only after the ToS are read and, ideally, the publisher answers.

## 4. Open questions
- Read the game's ToS (in-game settings page) for third-party-tool and data clauses.
- Are gather nodes shared across players on a map, or per player? (`MapWorldAloneInfo` hints at private instances.) A one-node in-game check by the user with two characters or a friend would settle it.
- Wire format and encryption of `GodNetClient` (DLL not decompiled; IL2CPP metadata only).
- Is `libxt4.0.0_*.so` an anti-tamper component? Unknown.

## 5. Capture checklist (approved plan: throwaway account, real Android tablet; written 2026-12-21)

Nothing here has been run. Do not link anything from the main account to the throwaway one.
1. Windows Mobile Hotspot on; tablet joins it. Wireshark with Npcap on the PC, capture on the hotspot adapter. Nothing installed on the tablet.
2. Start the capture BEFORE launching the game (the connection handshake must be in it).
3. Fresh account, play the tutorial until you can walk. Then, noting the clock time of each step: stand still 1 minute, open the bag, harvest one gather node, wait for it to respawn, close the game.
4. Save as .pcapng in `C:\Github\SXS\captures` (new folder, outside data folders; do not commit).
5. Analyse offline: `python scripts\pcap_probe.py captures\<file>.pcapng` (add `--timeline 1`, `--dump 1` for the busiest flow). The script only reads the file.
6. Stop rules: if the busy game flows read as RANDOM-LOOKING, report it and stop. No certificate, decrypting proxy or key extraction without asking the user again. The project rule in CLAUDE.md is the user's to change.

## 6. First capture result (run1, 2026-12-21, throwaway account, Galaxy Tab S6, PCAPdroid, 1.2 GB, about 71 minutes)

Analysed offline from `captures\run1.pcap` (pulled with adb). Contains the account's device ids and public IP: keep `captures\` private, never commit or share it.
- **Most bytes are asset downloads**: TLS to one publisher host (about 1.2 GB, almost all server to tablet). Random-looking, irrelevant. The probe's stop rule first fired on these; fixed to ignore one-way bulk flows.
- **The game stream is one UDP flow to port 8068** (about 3 MB, 25.5k packets, whole session). It is **KCP** (open protocol): 24-byte KCP headers in clear, conv id constant, push/ack segments, fragments reassembled by sequence number with no gaps. [measured]
- **It is NOT encrypted at the payload level**: reassembled streams contain readable text (client login info such as app version, device model, account provider name; config strings from the server). Entropy 4.7 up, 6.0 down (not random). [measured]
- **Framing decoded for the server-to-client stream**: records `F0 F0`, 16-bit length, 8 more header bytes, then a 2-byte prefix and a MessagePack body. 11,084 records cover the whole 1.89 MB with no leftovers. The client-to-server stream starts with a few extra bytes; framing not yet decoded. [measured]
- **Not yet done**: mapping record type numbers to message classes. The 16-bit field at header offset 4 takes values like 11618, 11502, 11103 (the 11xxx range matches the `Player*Data`/component opcodes in the decompiled code), but only 394 of 11,084 records matched a known GetOpCode, so that field may be a different id (serialize type vs opcode) or needs a second decoding step. No bag or map-entity message identified yet.
- **Conclusion**: passive capture of the user's own session is technically viable (open KCP, plain MessagePack). The stop rule did not apply to the game stream. Next steps, each needing the user's go-ahead only if they change method: (1) finish record-type mapping offline using the decompiled `[Key]` layouts; (2) a short capture with timed bag and harvest actions to find the bag and entity records; (3) decide the ToS and shipping question (section 3) before building anything for other players.

## 7. What every message in the capture is (2026-12-21, offline, `python scripts\sxs_stream.py captures\run1.pcap`)

Every server record is named without guessing: record header MsgType = `Common.MsgType` (MsgType.cs); the first 2 body bytes = class opcode (`GetOpCode()` of a Common class); the rest = that class's MessagePack. Records with a plain number as type (e.g. 325, 651) are RPC replies (number = request handle), still named by the opcode (e.g. PlayerRemoveItemsResponse). [measured]

Seen in the 71-minute session (server to client, 1.89 MB, 11,084 records): GAME_ROUND (fight rounds, 371, half the bytes), MAP_MSG_PACKAGE (3,342; wraps MAP_ENTITY_ADD/REMOVE, MAP_MODIFACTION_RUN, MAP_REGION_STATUS_UPDATE), GAME_ENTITY_LIST, MAP_ENTITY_LIST (6, one per map entry: the entity list of the map), MAP_START / MAP_START_COMPLETE (7), PLAYER_WORLD_MAP_PROGRESS_UPDATE (161), PLAYER_AWARD (359), PLAYER_BLACKBOARD_DATA_UPDATE (294), PLAYER_LITE_STATUS_UPDATE, PLAYER_TASK_UPDATE, PLAYER_CONNECT_ITEMS (1, the bag at login: 200 bytes on this fresh account), PLAYER_ENTER_GAME_SERVER, MAP_ACTIVEABLE_ENTITY_UPDATE, shop, chat, activity and achievement updates, plus many empty 61888 keep-alives.

Decoded so far: names and sizes only. Bodies are not yet decoded: a generic MessagePack read fails or misaligns inside entity component lists (components use class-specific/custom serialization, e.g. byte blobs `ZipedData`, polymorphic `EcComponent`), so decoding entities needs a schema-aware reader built from the `[Key]` classes in `decompiled\src_Console\Common`.
Open questions for the next pass: (1) what the 6 MAP_ENTITY_LIST messages contain (all entities of the map, or only those in view range?), (2) what a harvest looks like in MAP_MSG_PACKAGE (ENTITY_REMOVE then ADD, or a component State change), (3) where bag deltas arrive (PLAYER_AWARD and RPC replies such as PlayerRemoveItemsResponse are candidates; there is no PLAYER_BAG_UPDATE record in this run), (4) the client-to-server stream framing.
The up stream (client to server, 103 KB) has different leading bytes and is not decoded.

Housekeeping: `captures\` is listed in `.git/info/exclude` (local, untracked) so it cannot be committed by accident. The user said captures are never to be committed. The two scripts (pcap_probe.py, sxs_stream.py) contain no capture data; commit them or not at the user's choice.

## 8. Schema-aware decode of the saved capture (2026-12-21, offline; `python scripts\sxs_decode.py captures\run1.pcap ...`)

Tags: **[code]** = read in decompiled C# (formatters, class files); **[measured]** = checked against bytes of `captures\run1.pcap` (a throwaway account, 71 min); **[assumed]** = reasoning. No capture content is copied here beyond message/class names and field layouts. The player's own numeric id appears in the data; the script reports takes only as "self/other".

### 8.1 Wire layout found (all [code] + [measured], every one of the 6 lists and 3,000+ map records parse to the byte)
- Entity = msgpack `[ClassId, [ContainerId, EntityId], N, N components]`. Each **component = 2 RAW bytes opcode (u16 LE, the component class's `GetOpCode`) + msgpack body** (`[Key]` array). So the "generic MessagePack fails" in section 7 was this raw opcode prefix.
- **Polymorphic fields** (abstract/base types like `MySerializable`, `EntityLock`, `ActorTargetData`, the `Msg` of a map package) are the same: RAW u16 opcode + body; opcode 0 = null.
- **Floats are raw big-endian bytes with no 0xca marker** (a Vector3 is 12 raw bytes, Quaternion 16, a Single 4; scale 1.0 reads `3F800000`). Dates are msgpack ext (timestamp-like, 8 bytes; not converted). Nullable `bool?` may be nil (0xC0).
- Field types are taken from the `Deserialize` order in `MessagePack.Formatters*\*Formatter.cs`; names from the class files (names missing for classes with a custom layout: shown as k0, k1).
- MAP_MSG_PACKAGE = `[[MsgType, polymorphic Msg]...]`; items seen: MapEntityAddMsg (container, EcEntity, LoEntityId), MapEntityRemoveMsg (container, EntityId, UserData), MapModificationMsg (container, polymorphic modification), MapRegionStatusUpdateMsg.
- **Client-to-server stream (section 7 item 4) [measured]**: 16-byte header `F0 F0 | len u16 | MsgType u16 | 00 00 | 8 bytes (request handle)` then body. 4,685 records cover all 103,530 bytes. MsgType 203 = empty keep-alive (3,109), 547 = RPC request (body = u16 opcode + msgpack of the request class, e.g. PlayerMapMoveRequest, PlayerStageTouchRequest), 231 = enter game. About 800 requests have opcodes not in the decompiled tree (generated RPC classes, not named).
- Coverage: besides the map messages, 2,972 of 3,893 non-empty server records decode (including PLAYER_AWARD 345/359). Not decoded: fight rounds, lite status, task updates, shop updates, the login bag (`PlayerConnectItems`) because their element types are polymorphic Mongo wrap classes without schema.

### 8.2 Answers
1. **Entity lists are NOT the whole map.** The 6 MAP_ENTITY_LIST messages (one per map entry) hold 5 to 64 entities: the world-map list (64 entities) spans only x 163-192, y 89-133 of a map whose placements span x 10-218, y 26-161 (table placements of the 80xx class family: 1,087 on the map, 71 inside that window). Later map messages add and remove entities as the player moves: 1,752 Add and 2,299 Remove in the session, 166 distinct 80xx nodes seen on the shared world map over the whole session. So the server streams what is near the player (view range). [measured; the exact range rule is not read, the window above is the observed extent]
   - Container ids: small numbers (29xxx) are private per-player story/tutorial instances; one large id (2^48 + n) is the shared world map where other players' characters (class 3001) are visible. [measured]
   - Each entity's state: `WorldStageComponent.State` (0 = available, 1/2 = used/progressed for stage objects), `GridTransformComponent.MyPos` (tile X,Y), `EntityLockComponent.IsUnlocked`, `EntityPlayerInteractionComponent`, `EntitySourceComponent`. Gather/ore/chest nodes are classes 80xx-86xx (stage type with `StageResultAward`); class 8011 Gold Ore, 8021 Steel Ore, 8031/8032 Bellflower taps (names from notes\facts.md N002). [code + measured]
2. **A harvest [measured, matches the user's own touches]:** the client sends `PlayerStageTouchRequest` (MapId, EntityId, EntityClassId, Index, own tile position); about 0.2 s later one package carries `MapEntityRemoveMsg` for that node with UserData `LongData(player id)` (= taken by that player) and the server pushes `PLAYER_AWARD` in the same instant. 182 own takes were found; 181 had a PLAYER_AWARD within 1 s, and the requests 1-to-1 line up with the Remove times (median 0.21 s). `EntityUpdatePlayerInteractionModification` (Interact true/false + player id) marks someone is touching a node (592 seen), `StageStateUpdateModification` (PreState to CurState, param = player id) is the state change for stage objects (21, e.g. 0 to 1 to 2 for multi-step objects), `EntityLockUpdateModification` unlocks nodes (33). Remove without UserData = left the view range (1,089), so "gone" without LongData is NOT "taken".
   - **Other players' takes are visible** on the shared world map: 148 Remove-with-LongData carried another player's id (e.g. 49 Bellflower taps). So node state is shared (public) there. [measured]
   - **Respawn timing [measured, small sample, public nodes]:** a node taken by someone reappears as a new Add at the same tile. Ore (8011/8021) median 3 s (22 of 29 for 8021), Bellflower 8031 about 8 s; these match the short refresh intervals (3, 10) in `TbMapAreaInfo.RefreshIntervals` (also 300/720/3600/1800 s in the same arrays). Longer gaps (60-1,900 s) in the same data are mostly the node coming back into view, not the true respawn, so only the short ones are clean. One own-taken 8016 plant reappeared after 1,200 s and another after 2,014 s (n=2). Fixed respawn per class is NOT proven by this run; it needs a capture standing next to nodes.
3. **Bag changes** arrive as `PLAYER_AWARD` (PlayerAwardMsg: DataList of AwardId = item id, Amount, optional SourceData.SourceOperate such as 48 = ExploreAward, 16 = OpenChest) pushed at the instant of the action, plus RPC replies (PlayerRemoveItemsResponse for spending, 7 seen). There is no PLAYER_BAG_UPDATE record in this run. The full bag at login is `PLAYER_CONNECT_ITEMS` (not decoded). Amounts seen per own take (this account, early levels): 8015 plant = EXP 10 + Green Grains 1-2; 8211 EXP 11; 8310 chest 567-964 Rolla; 8311 1,915-2,013 Rolla; 8300 Stone 57-101; 8305 item 42001 59-93; 8340 Raw Ore 46-85; 8601 mixed. [measured]

### 8.3 What a planning tool could learn (from a saved or live session)
Taken nodes and who took them (own and other), the tile and class of every node near the player, lock/state of nodes, own harvest amounts (awards per take), measured respawn gaps, daily-cap effects only indirectly. It cannot see nodes away from the player, the server's own respawn timer, or per-account daily caps (no cap counter appeared in the map messages; `PLAYER_WORLD_MAP_PROGRESS_UPDATE` and `PlayerWorldPeriodicityInteractionCountUpdate` were not decoded here).

### 8.4 Account-risk view (offline vs live) [assumed, no ToS read]
- Reading the saved file (what this section did): passive, no contact, no change. Zero risk to any account.
- The same decode run live on a passive packet capture (mirror/hotspot, no game process touched): same low-risk class as section 2 method 4; the server sees only normal traffic. The new facts make it more concrete: no keys needed, plain KCP + MessagePack, so no TLS-breaking would be required.
- Anything that sends or changes packets, or reads the game process, is a different category (method 5/6) and is not what this does. The client-to-server decode is only for understanding requests; building requests would be automation and is out of scope.
- Shipping to other players: the layout depends on exact opcodes and class layouts of this game build; every game update can shift them (re-run the script on the new decompile). A tool that tells players about other players' positions/takes may breach the ToS or privacy expectations. Screenshots-first stays the shippable route.

### 8.5 Verification and limits
Matched against the player's own actions (touch requests with entity ids and tile positions matching the entities in the lists; 181/182 awards at the Remove instant) and against the game tables (class names/ids, item ids; Green Grains 8101 and Stone 42000, Raw Ore 41300 exist in `TbItemInfo`). The user's step times were not in section 5 (it only has the checklist), so the time-of-day matching to the checklist was not done: ask for them if a clean harvest/respawn test of one node is wanted. Unsupported: fight records, shop/task/hang-up updates, `PlayerStatusEffectDataWrap` inside MapStatusAgentComponent (1 package), the login bag.

## 9. Terms of Service, read 2026-12-22 (supersedes "not accessed" above)
https://agreement.boltray.net/agreement?lang=en ("Last Updated: July 30, 2026"). Summary in our words:
- Art. 4.1 bans using the service through third-party software/plug-ins not developed or licensed by BOLTRAY, and making or distributing such software; also reverse engineering/decompiling, "stealing network data" and tools made for that. Penalties run up to a permanent ban.
- Art. 3.1 bars commercial use of game content and spreading it over networks without written consent (affects using game art in a public hub).
- Not stated: whether a passive read-only capture of one's own traffic counts. Do not ship a capture client without written permission (support: CS@boltray.net). Screenshot and manual entry do not touch the game or its traffic.
