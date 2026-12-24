# Can the game tell that a capture is running? (checked 2026-12-23)

Static read of the pulled app (apk_pull\, APKs dated 15 Dec) and the patch 173 game code. Nothing was run, changed or sent.

**Conclusion: assume yes.** PCAPdroid runs as an Android VPN, and the app carries code that reads VPN and network-interface state. What is reported and whether anyone acts on it cannot be determined from these files.

## Found in the Java code (classes*.dex, 156,855 methods scanned for calls)
| Who | What it does |
|---|---|
| AppsFlyer (marketing SDK) | `hasTransport(4)` (= Android VPN); builds `isVpnEnabled`, `vpnUnderlyingTransport`, `devicePrivateVpnAddress` fields; refers to `/proc/net/tcp` |
| NetEase HTProtect (anti-cheat) | its readable network check only takes the `wlan0` (Wi-Fi) address, so it is NOT shown to look for a VPN; the native part is hidden |
| NetEase Qiyu/NIM (customer service), Alibaba netspeed, CrashSight | also read VPN state, for networking or crash reports |

The publisher's SDK wraps the anti-cheat in `com.joybox.sdk.plug.YidunRiskPlugin`: init, `setRoleInfo` (ties it to the character), `getTokenAsync` (device and cheat tokens), `reportRiskCheatToken`, touch-event registration.

## Not established
- What `libNetHTProtect.so` collects: its strings are hidden (no readable VPN or capture terms), so a text search proves nothing either way.
- Whether the anti-cheat is switched on: its keys are not in the app's assets (they may come from the server). The code has an on/off setting read from online config. On `Login_Success` it is written to send a device token and pass the user id to the anti-cheat.
- Anything server-side: how tokens or reports are judged.
- Game C# (Console, Assembly-CSharp): no VPN, capture or anti-cheat names found by text search.
- No PCAPdroid or capture-app package name found in the manifest or the Java strings searched.

Game terms restrict capture tools (see notes\live_data.md section 9).

## What is watched, and what not to do (added 2026-12-23)
| Behaviour | Evidence | Status |
|---|---|---|
| Simulated taps/swipes (auto-clickers, adb input) | publisher plugin `simulateClick` -> `HTProtect.registerTouchEvent` per scene; NetEase's risk-engine overview states simulated-click detection | code + vendor page |
| Fake key presses | HTProtect reads each key event's device id, name, source and flags | code |
| Extra displays | HTProtect registers a display listener (screen mirroring can create one; purpose not stated) | code, purpose assumed |
| Memory editors, debuggers, modifiers, "accelerators" | NetEase product and overview pages ("accelerator" may mean speed hack or network booster: unclear) | vendor page |
| Root, emulator | the SDK offers these queries (Cocos integration guide) | vendor guide |
| VPN on | AppsFlyer and other bundled SDKs read it; NetEase pages read do not mention VPN, proxy or packet capture | code |
| Player reports | report reasons include illegal script/plug-in, suspected bot, cheating | game code |

Ban reasons in game code: using plug-ins, illegal speech, refunds reaching 50% of total top-up, voucher balance negative for a while, other.
Vendor pages: https://dun.163.com/product/phone-game , https://support.dun.163.com/documents/761315885761396736?docId=765663777729720320 , https://service.cocos.com/document/en/neteaseyidun.html

Our own use on 2026-12-23: PCAPdroid (VPN) on during play, and camera drags sent over adb (simulated swipes) into the game. The native library was deliberately not unpacked.
