import json
import unittest
from types import SimpleNamespace
from host import contract


class LicenseTest(unittest.TestCase):
    def setUp(self):
        self.c, self.sender, self.responses, _ = contract(
            'contracts/license_junction.py', 'LicenseJunction', 'owner', '["MIT","Apache-2.0"]'
        )
        self.snapshot = [
            {"licenseId": "Apache-2.0", "isDeprecatedLicenseId": False},
            {"licenseId": "GPL-2.0", "isDeprecatedLicenseId": True},
        ]

    def feed(self, *snapshots):
        self.responses.extend(SimpleNamespace(status=200, body=json.dumps({"licenses": s})) for s in snapshots)

    def test_alternative_and_blocker(self):
        for key, options, state in [
            ('passing', ['GPL-2.0', 'Apache-2.0'], 'CLEARED'),
            ('blocked', ['GPL-2.0', 'Nonexistent-Id'], 'BLOCKED'),
        ]:
            self.c.open_release(key, json.dumps({'lib': options}))
            self.feed(self.snapshot, list(reversed(self.snapshot)))
            self.c.assess(key)
            row = json.loads(self.c.get_release(key))
            self.assertEqual(row['state'], state)
        self.assertEqual(row['blockers'], {'lib': {'GPL-2.0': 'DEPRECATED', 'Nonexistent-Id': 'UNKNOWN'}})

    def test_failed_consensus_and_unauthorized_keep_open(self):
        self.c.open_release('draft', '{"lib":["Apache-2.0"]}')
        before = self.c.get_release('draft')
        self.sender.sender_address = 'outsider'
        with self.assertRaisesRegex(ValueError, 'OWNER_REQUIRED'):
            self.c.assess('draft')
        self.sender.sender_address = 'owner'
        self.feed(self.snapshot, [])
        with self.assertRaisesRegex(ValueError, 'VALIDATORS_DISAGREE'):
            self.c.assess('draft')
        self.assertEqual(self.c.get_release('draft'), before)
