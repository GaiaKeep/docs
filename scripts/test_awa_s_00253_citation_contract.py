"""Doc-contract lint for finding awa-s-00253 (citation quorum advertising).

ENTAIL-AGENT-NATIVE-FS.md carries two commitments at once: sections 6.2, 7.1
and 9(d) present the citation's signer set as a verifiable quorum
certificate, while section 13's Defer withholds exactly that guarantee —
"Until then the signature set must not be advertised as externally
verifiable, because it can certify a commit that never happened" — because
the commit quorum is still unbuilt ("The commit quorum has to be built",
STORAGE-DIRECTION.md). The external contract must not promise a
third-party-verifiable quorum until one exists.

Run standalone: python3 scripts/test_awa_s_00253_citation_contract.py
"""

import os
import re
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))

DOCS_SPEC = os.path.join(HERE, os.pardir, "docs", "design", "ENTAIL-AGENT-NATIVE-FS.md")
GFS_SPEC = os.path.join(HERE, os.pardir, os.pardir, "gfs", "docs", "ENTAIL-AGENT-NATIVE-FS.md")

# Phrases that advertise the commit signature set as an externally verifiable
# quorum: the section 6.2 RDA claim, the section 7.1 component-cut checklist
# item, and the section 9(d) example citation shipping signer counts.
ADVERTISING_PATTERNS = (
    r"quorum notarisation instead",
    r"epoch-fenced quorum certificate",
    r"root_pub, 7/9\+5/7 signers",
)

# Where the advertising stood, the corrected text must state the deferral.
DEFERRAL_LANGUAGE = (
    "per §13's Defer",
    "is **not** third-party-verifiable",
)

# Section 13's Defer keeps withholding the guarantee the contract advertised.
WITHHELD_WORD = 'withhold the word "quorum"'
WITHHELD_VERIFIABILITY = "the signature set must not be advertised as externally verifiable"


def read_text(path):
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read()


class CitationContractQuorumAdvertisingTest(unittest.TestCase):
    """awa-s-00253: the citation contract must not advertise a verifiable
    quorum the deferred commit path cannot back."""

    def assert_no_quorum_advertising(self, path):
        text = read_text(path)
        name = os.path.relpath(path, HERE)
        for pattern in ADVERTISING_PATTERNS:
            match = re.search(pattern, text)
            self.assertIsNone(
                match,
                "%s still advertises quorum verifiability at %r"
                % (name, match.group(0) if match else pattern),
            )
        for phrase in DEFERRAL_LANGUAGE:
            self.assertIn(
                phrase, text, "%s lost the section 13 Defer language %r" % (name, phrase)
            )
        self.assertIn(WITHHELD_WORD, text)
        self.assertIn(WITHHELD_VERIFIABILITY, text)

    def test_citation_contract_does_not_advertise_verifiable_quorum(self):
        self.assert_no_quorum_advertising(DOCS_SPEC)
        # The two repositories carry the same spec; check the sibling copy when
        # it is checked out next to this one.
        if os.path.exists(GFS_SPEC):
            self.assert_no_quorum_advertising(GFS_SPEC)


if __name__ == "__main__":
    unittest.main()
