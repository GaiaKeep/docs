"""Doc-contract lint for finding awa-p-00012 (metadata-plane identifiers).

SPECIFICATION.md (both mirrors) names the cnode `cid` and the `vid` in its own
key-lifetime lint (§13.1 third clause, §17) yet defined both as
HMAC(K_mid, canonical ...) with K_mid = HKDF(K_L, "mid") surviving every shred,
on cnodes that §7.3 sends to WORM as class = MANIFEST parcels, with §12.2 D-3
stating that `rel` is often MRN-derived — a confirmation oracle whose inputs
are guessable. §18.5 recorded that as "still open" and §18.9 ledger #3 as
RECORDED for the metadata plane.

The resolution carries D-3's own sealing fix one plane up: every
identifier-bearing field of a cnode body (rel first) is sealed under the
file's own key K_obj before the body is canonically hashed into cid/vid and
written as a MANIFEST parcel, so a withdrawal destroys the only key that
reconstructs the ids' inputs. Ids' constructions, the key hierarchy, the id
widths and vid's recompute consumer are unchanged. Both mirrored copies of the
specification must carry the resolution.

Run standalone: python3 scripts/test_awa_p_00012_metadata_plane_seal.py
"""

import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))

DOCS_SPEC = os.path.join(HERE, os.pardir, "docs", "design", "SPECIFICATION.md")
GFS_SPEC = os.path.join(HERE, os.pardir, os.pardir, "gfs", "docs", "SPECIFICATION.md")

# The §18.5 paragraph must no longer claim the metadata plane is open, and must
# state the sealing rule and the D-3 provenance instead.
STILL_OPEN = "**Still open and not claimed as closed:** the metadata plane"
RESOLVED_HEAD = "for the metadata plane, by D-3's fix carried one plane up"
SEALED_BEFORE_HASH = "is sealed under the"
FILE_OWN_KEY = "file's own key `K_obj`"

# §18.8's owed bullet must be resolved, and the write-path refusal must be
# tightened to plaintext under keys a withdrawal leaves alive.
BULLET_FORECLOSED = "That rule forecloses neither resolution"
BULLET_RESOLVED = "metadata plane's content-derived identifiers — RESOLVED"
REFUSAL_TIGHTENED = "any key a withdrawal leaves alive"

# §18.9 ledger #3 must be fully RESOLVED, not RECORDED for the metadata plane.
LEDGER_RECORDED = "**RECORDED for the metadata plane**"
LEDGER_RESOLVED = "for the metadata plane by §12.2 D-3's sealing fix"


def read_text(path):
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read()


class MetadataPlaneSealLint(unittest.TestCase):
    """awa-p-00012: cid/vid inputs must be sealed under the file's own key."""

    def assert_metadata_plane_resolved(self, path):
        text = read_text(path)
        name = os.path.relpath(path, HERE)
        self.assertNotIn(STILL_OPEN, text, "%s still records the metadata plane as open" % name)
        self.assertIn(RESOLVED_HEAD, text, "%s lost the D-3 provenance of the resolution" % name)
        self.assertIn(SEALED_BEFORE_HASH, text, "%s lost the sealing rule on cnode bodies" % name)
        self.assertIn(FILE_OWN_KEY, text, "%s lost the K_obj sealing key" % name)
        self.assertNotIn(
            BULLET_FORECLOSED, text, "%s still says the metadata-plane rule forecloses nothing" % name
        )
        self.assertIn(BULLET_RESOLVED, text, "%s owed bullet is not marked RESOLVED" % name)
        self.assertIn(
            REFUSAL_TIGHTENED, text, "%s refusal does not scope by key lifetime of a withdrawal" % name
        )
        self.assertNotIn(LEDGER_RECORDED, text, "%s ledger still RECORDs the metadata plane" % name)
        self.assertIn(LEDGER_RESOLVED, text, "%s ledger metadata-plane half is not RESOLVED" % name)

    def test_metadata_plane_relatives_sealed_under_kobj(self):
        self.assert_metadata_plane_resolved(DOCS_SPEC)
        # The two repositories carry the same spec; check the sibling copy when
        # it is checked out next to this one.
        if os.path.exists(GFS_SPEC):
            self.assert_metadata_plane_resolved(GFS_SPEC)


if __name__ == "__main__":
    unittest.main()
