"""Source contract for finding awa-s-00203 (publish-path stage profiling, digest hoist).

The publish path stores blocks strictly one at a time on the caller thread, and
nothing ranks its serial stages: writeBatch seals/identifies in parallel but
store() then recomputed each stored block's ciphertext sha-256 serially. The
fix adds per-stage caller-thread wall-nanosecond counters to StorageEngine.Stats
(STAGE_NAMES, stageNanos, stageCalls, written by addStageNs) and hoists the
ciphertext digest out of the serial store loop into the already-parallel seal
stage of both publish paths (the NONE-object path and the identified path),
passing it to a store() overload. The digest recorded on the wire, in the index
and in receipts is computed from the same ciphertext bytes either way, so no
behaviour, default or stored format changes.

Run standalone: python3 scripts/test_awa_s_00203_publish_stage_profile.py
"""

import os
import re
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))

ENGINE = os.path.join(HERE, os.pardir, os.pardir, "gfs", "src", "main", "java",
                      "io", "cresco", "gfs", "core", "engine", "StorageEngine.java")

STAGES = ("readcut", "batch", "identify", "seal", "digest", "chain", "star")


def read_text(path):
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read()


class PublishStageProfileTest(unittest.TestCase):
    """awa-s-00203: the publish path must measure its stages, and the ciphertext
    digest must be made where sealing already runs in parallel, not serially
    block by block in store()."""

    def test_publish_stage_tables_added_and_digest_hoisted_out_of_the_serial_store_loop(self):
        text = read_text(ENGINE)
        # the stage tables exist and name the publish path's stages
        self.assertIn("public final long[] stageNanos = new long[STAGE_NAMES.length];", text)
        self.assertIn("public final long[] stageCalls = new long[STAGE_NAMES.length];", text)
        names = re.search(r"STAGE_NAMES\s*=\s*\{([^}]*)\}", text)
        self.assertIsNotNone(names, "Stats carries no STAGE_NAMES table")
        self.assertEqual(tuple(s.strip().strip('"') for s in names.group(1).split(",")), STAGES)
        self.assertIn("private void addStageNs(int stage, long ns)", text)
        for stage in STAGES:
            self.assertIn("addStageNs(Stats.STAGE_%s" % stage.upper(), text,
                          "stage %r is never recorded" % stage)
        # the digest is no longer recomputed unconditionally on the caller thread
        self.assertNotIn("String digest = CryptoBox.sha256Hex(ciphertext);", text,
                         "store() still computes the ciphertext digest on every store")
        self.assertIn("String publishId, String digest) throws Exception {", text,
                      "store() cannot take a caller-held digest")
        # the identified path makes it beside sealing, in parallel, and passes it down
        self.assertIn("if (what[i] == SEAL) { ct[i] = codec.seal(d, idt[i]).ciphertext; "
                      "dig[i] = CryptoBox.sha256Hex(ct[i]); }", text)
        self.assertIn("if (what[i] == SEAL) store(c, d, bids[i], ct[i], b.length, writes, placed, "
                      "pinned, publishId, dig[i]);", text)
        # so does the NONE-object path
        self.assertIn("ctd[i] = CryptoBox.sha256Hex(ct[i]);", text)
        self.assertIn("store(c, d, bid, ct[i], blocks.get(i).length, writes, placed, pinned, "
                      "publishId, ctd[i]);", text)


if __name__ == "__main__":
    unittest.main()
