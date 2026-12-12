"""Doc-contract lint for findings awa-p-00006, awa-p-00011 and awa-p-00270 (D-3 / WORM oracles).

Section 12.2 D-3's Required — "encrypt the whole entry body under the file's own key", "keep no
unsalted plaintext digest anywhere" — must be (a) recorded as applied to the extract format
(`ExtractEnum "gfs-enum/2"`, whose body is sealed under the file's own K_obj[i], whose digest is
keyed, and whose only clear field per entry is leaf_i) at D-3 itself in BOTH mirrors, since no code
implements the format yet and nothing else guards it; (b) applied to the manifest writer — the
format definitions in both mirrors must no longer carry an unsalted whole-file `sha256` in the
manifest tuple (the keyless confirmation oracle), and the docs mirror's prose must carry the same
strike the gfs mirror already records; and (c) the §18.8 no-plaintext-function write-path refusal
for `class = MANIFEST` parcels must bind every cartridge, not only cartridge 1.

Mirrors checked: the public docs mirror (docs/docs/design) and the private source (gfs/docs).
Run standalone: python3 scripts/test_awa_p_d3_worm_oracles.py
"""

import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))

DOCS_SPEC = os.path.join(HERE, os.pardir, "docs", "design", "SPECIFICATION.md")
DOCS_STORE = os.path.join(HERE, os.pardir, "docs", "design", "STORAGE-DIRECTION.md")
GFS_SPEC = os.path.join(HERE, os.pardir, os.pardir, "gfs", "docs", "SPECIFICATION.md")
GFS_STORE = os.path.join(HERE, os.pardir, os.pardir, "gfs", "docs", "STORAGE-DIRECTION.md")


def read_text(path):
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read()


class AwaP00006ExtractEnumD3Applied(unittest.TestCase):
    """awa-p-00006: D-3 must record that its Required remedy is applied in the
    extract format (gfs-enum/2) in both mirrors, and the format must be
    gfs-enum/2 everywhere it is defined."""

    def test_d3_required_records_format_applied_and_format_is_gfs_enum_2(self):
        for path in (DOCS_SPEC, GFS_SPEC):
            with self.subTest(spec=path):
                text = read_text(path)
                self.assertIn(
                    "APPLIED TO THE FORMAT 2026-09-19",
                    text,
                    "%s never records that the extract format applied D-3" % os.path.relpath(path, HERE),
                )
                self.assertIn('ExtractEnum  "gfs-enum/2"', text)
        for path in (DOCS_STORE, GFS_STORE):
            with self.subTest(store=path):
                self.assertIn('ExtractEnum  "gfs-enum/2"', read_text(path))


class AwaP00011ManifestFileMac(unittest.TestCase):
    """awa-p-00011: the manifest's whole-file field must be HMAC(K_obj, ...) —
    keyed under the file's own object key — never an unsalted sha256, in the
    format definitions of both mirrors, and the docs mirrored prose must carry
    the applied-decision strike."""

    def test_manifest_whole_file_digest_is_keyed_in_both_format_mirrors(self):
        for path in (DOCS_STORE, GFS_STORE):
            with self.subTest(store=path):
                text = read_text(path)
                self.assertNotIn(
                    "{ format, k, m, block_size, key_id, sha256, [sid…] }",
                    text,
                    "%s still defines an unsalted whole-file manifest digest on WORM"
                    % os.path.relpath(path, HERE),
                )
                self.assertIn("file_mac = HMAC(K_obj, file)", text)

    def test_docs_spec_mirror_carries_the_applied_manifest_refusal(self):
        text = read_text(DOCS_SPEC)
        self.assertIn("Applied to the manifest writer 2026-09-19", text)
        self.assertIn("~~the manifest whole-file `sha256`~~", text)
        self.assertIn("**APPLIED 2026-09-19.**", text)


class AwaP00270EveryCartridgeRefusal(unittest.TestCase):
    """awa-p-00270: the no-plaintext-function refusal for class = MANIFEST
    parcels binds every cartridge (§16 item 14, §18.8, ledger row 3), not only
    cartridge 1: §18.6's asymmetry makes a violating field on any later
    cartridge as unrecoverable as on the first."""

    def test_docs_mirror_binds_every_cartridge(self):
        text = read_text(DOCS_SPEC)
        self.assertNotIn("Cartridge 1 may carry", text)
        self.assertNotIn("non-foreclosing rule for cartridge 1", text)
        self.assertNotIn("cartridge 1 may carry without foreclosing", text)
        self.assertIn("No cartridge may carry", text)
        self.assertIn("binds every cartridge", text)

    def test_gfs_mirror_binds_every_cartridge(self):
        text = read_text(GFS_SPEC)
        self.assertNotIn(
            "only under the §18.8 write-path refusal, which is now armed", text
        )
        self.assertIn(
            "except under the §18.8 write-path refusal, which binds every cartridge",
            text,
        )


if __name__ == "__main__":
    unittest.main()
