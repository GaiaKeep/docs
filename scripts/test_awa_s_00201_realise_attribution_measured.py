"""Doc contract for finding awa-s-00201 (the realise funnel's cost is measured).

Benchmarks' realise section said where the time goes (the read from shared
storage, the core's decryption, the push, the node's verify and write) is "not
yet measured", and left 8 flows among the unmeasured. The follow-up run (E18
LT-B1, 2026-10-29, on the validation deployment, recorded in
gfs/docs/LIVE-TIER.md) measured it: 87 % of a 1-flow push waited on reads,
read ahead / GFS-LFM-2 / pieces lifted the 4-flow rate to 358-372 MB/s, at 4
flows the leader ran its core at 3.5-5 of 8 CPUs with its broker saturated, and
the node leg's 2.3-3.1 GB/s is not reachable through one leader: the node-pull
next step waits on an owner decision to release per-block data keys to a live
node. The page must carry that measurement instead of the stale claim.

Run standalone: python3 scripts/test_awa_s_00201_realise_attribution_measured.py
"""

import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))

BENCH = os.path.join(HERE, os.pardir, "docs", "built", "benchmarks.md")

# The retired claim: attribution unmeasured, 8 flows undriven.
STALE = (
    "not yet measured",
    "the cores ran at the default cap of 4 flows",
)

# The measured answer that must stand in its place.
MEASURED = (
    "E18 LT-B1 follow-up, 2026-10-29",
    "at 1 flow 87 % of the push waited on reads",
    "358\u2013372 MB/s",
    "3.5\u20135 of 8 CPUs",
    "not reachable through one leader",
    "release per-block data keys to a live node",
)


def read_text(path):
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read()


class RealiseThroughputMeasuredTest(unittest.TestCase):
    """awa-s-00201: the realise warning must state the measured limit (the
    relay through the core's leader), not the retired "not yet measured" claim."""

    def test_realise_warning_carries_the_measured_attribution(self):
        text = read_text(BENCH)
        self.assertIn('!!! warning "Open: realise throughput"', text)
        for phrase in STALE:
            self.assertNotIn(phrase, text,
                             "benchmarks.md still calls the realise path unmeasured: %r" % phrase)
        for phrase in MEASURED:
            self.assertIn(phrase, text,
                          "benchmarks.md lost the measured realise attribution: %r" % phrase)


if __name__ == "__main__":
    unittest.main()
