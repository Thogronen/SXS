"""Completeness gate for the unified fight engine: python scripts\\test_ue_ledger.py
Fails while any component type, PropType, stage type, stage status or temporary effect is neither handled
nor deliberately left out, or when a verdict no longer matches the code or the data."""
import collections, unittest

import ue_ledger as L
import ue_ledger_rank as K


class Ledger(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.led = L.build()

    def test_every_kind_has_items(self):
        kinds = {r[0] for r in self.led.rows}
        self.assertEqual(kinds, set(L.KINDS))

    def test_verdicts_match_code_and_data(self):
        self.assertEqual(self.led.broken, [], "\n".join(self.led.broken))

    def test_left_out_has_a_reason(self):
        self.assertEqual([r[:2] for r in self.led.rows if r[2] == L.LEFT and not r[3].strip()], [])

    def test_every_open_item_is_ranked_with_reasons(self):
        rows = K.rank()
        self.assertEqual(sorted(r[:2] for r in rows), sorted(r[:2] for r in self.led.rows if r[2] == L.OPEN))
        bare = [r[:2] for r in rows if not r[4] or r[5] == "no engine reads it and no decision"]
        self.assertEqual(bare, [])

    def test_crossed_off_items_are_not_open(self):
        still = {r[:2] for r in self.led.rows if r[2] == L.OPEN}
        self.assertEqual([d[:2] for d in L.D.DONE if d[:2] in still], [])

    def test_nothing_unaccounted(self):
        missing = collections.defaultdict(list)
        for kind, name, verdict, _, _ in self.led.rows:
            if verdict == L.OPEN:
                missing[kind].append(name)
        if missing:
            self.fail("unaccounted (details in notes\\ue_ledger.md):\n" + "\n".join(
                "  %s (%d): %s" % (k, len(v), ", ".join(v[:8]) + (" ..." if len(v) > 8 else ""))
                for k, v in missing.items()))


if __name__ == "__main__":
    unittest.main()
