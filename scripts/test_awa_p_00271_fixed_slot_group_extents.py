"""Doc-contract lint for finding awa-p-00271 (exact sizes survive under K_meta).

SPECIFICATION.md's ledger #25 recorded that after a withdrawal destroys K_obj,
any K_meta holder still recovers each withdrawn object's exact size from
sum(lens[n]) and from invertible group offsets, for the 30-year life of the
media — dispositioned RECORDED with only the fixed-quantum rule *required*.
The adopted fix states the rule normatively: every row-group of the chunk
occupies one fixed slot of constant extent S declared in §18.4, so no extent
or offset difference under K_meta is a function of any object's true length;
M5 verifies it and the §17 D-1 round-trip test enforces it; ledger #25 is
RESOLVED. Both mirrored copies of the specification must carry the rule.

Run standalone: python3 scripts/test_awa_p_00271_fixed_slot_group_extents.py
"""

import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))

DOCS_SPEC = os.path.join(HERE, os.pardir, "docs", "design", "SPECIFICATION.md")
GFS_SPEC = os.path.join(HERE, os.pardir, os.pardir, "gfs", "docs", "SPECIFICATION.md")

REQUIRED_STATEMENT = "fixed slot of constant extent `S`"
PADDING_RULE = "**The group-extent padding rule (D-1; §18.7 M5, blocking).**"
ROUND_TRIP_TEST = "The M5 group-extent round-trip (§18.4)"
M5_ADOPTED = "group extents are padded to the fixed"
M5_OLD_REQUIRED_ONLY = "group extents must be padded to a"
LEDGER_RECORDED = "**RECORDED as blocking.**"
LEDGER_RESOLVED = "**RESOLVED.** The fixed-slot rule is stated in §18.4"


def read_text(path):
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read()


class FixedSlotGroupExtentsLint(unittest.TestCase):
    """awa-p-00271: no K_meta field may be a function of an object's true length."""

    def assert_fixed_slot_rule_applied(self, path):
        text = read_text(path)
        name = os.path.relpath(path, HERE)
        self.assertIn(REQUIRED_STATEMENT, text, "%s never adopts the fixed-slot group offsets" % name)
        self.assertIn(PADDING_RULE, text, "%s lost the §18.4 padding rule" % name)
        self.assertIn(ROUND_TRIP_TEST, text, "%s lost the §17 M5 round-trip test" % name)
        self.assertIn(M5_ADOPTED, text, "%s M5 does not state the rule as adopted" % name)
        self.assertNotIn(
            M5_OLD_REQUIRED_ONLY,
            text,
            "%s still only requires fixed-quantum extents instead of adopting them" % name,
        )
        self.assertNotIn(LEDGER_RECORDED, text, "%s ledger still RECORDS finding #25 as blocking" % name)
        self.assertIn(LEDGER_RESOLVED, text, "%s ledger #25 is not RESOLVED" % name)

    def test_group_extents_padded_to_fixed_slot(self):
        self.assert_fixed_slot_rule_applied(DOCS_SPEC)
        # The two repositories carry the same spec; check the sibling copy when
        # it is checked out next to this one.
        if os.path.exists(GFS_SPEC):
            self.assert_fixed_slot_rule_applied(GFS_SPEC)


if __name__ == "__main__":
    unittest.main()
