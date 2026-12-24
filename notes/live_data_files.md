# Live data decode: where everything is (2026-12-21)

Task: decode the user's own saved capture offline (no new capture, no server contact) to learn what a planning tool could read about gather nodes, harvests and bag changes. Result summary: `notes\live_data.md` section 8; findings LD001-LD005 in `notes\facts.md`.

## Files needed to look at this again
| File | Role |
|---|---|
| `captures\run1.pcap` | Raw capture (private, never commit; excluded locally in `.git/info/exclude`). The real source. |
| `captures\kcp_down.bin`, `captures\kcp_up.bin` | Reassembled server / client streams. Optional, rebuildable from the pcap. |
| `scripts\sxs_decode.py` | The decoder (schema-aware). Decodes on the fly; writes no output files. |
| `scripts\sxs_stream.py` | KCP reassembly and record naming. Imported by the decoder. |
| `scripts\pcap_probe.py` | pcap/pcapng reader. Imported by the decoder. |
| `decompiled\src_Console\` | Game classes. The decoder reads field layouts from here at every run; must stay in place. |
| `notes\live_data.md` | Desk study, first capture result (6, 7) and decode results (8). |
| `notes\facts.md` | LD001-LD005 at the end. |
| `notes\handoff_live_data_decode.md` | Earlier brief from the study session. |

The three scripts are not committed (commit or not, user's choice).

## Commands (from C:\Github\SXS, a few seconds each)
```
python scripts\sxs_decode.py captures\run1.pcap --summary
python scripts\sxs_decode.py captures\run1.pcap --nodes 8011,8021,8031
python scripts\sxs_decode.py captures\run1.pcap --up PlayerStageTouchRequest
python scripts\sxs_decode.py captures\run1.pcap --dump PLAYER_AWARD --n 5
python scripts\sxs_decode.py captures\run1.pcap --timeline MAP_ENTITY_LIST
```

## Key results in one place
- Server sends only entities near the player (about 30 x 45 tiles), not the whole map.
- Harvest = touch request, then about 0.2 s later a node Remove with the taker's id plus an item award in the same instant. Other players' takes are visible.
- Bag changes come as PLAYER_AWARD (item id, amount) and RPC replies for spends.
- Client moves go up as tile paths, so the server knows the player's position.
- Not done: clean respawn timing (needs a short capture beside one node), per-class interval table from the game tables, login bag and fight/shop/task messages.
- Ruled out here: sending or altering traffic (project rule: read-only, offline).
