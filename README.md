# License Junction

License Junction gives release teams a reproducible decision about the declared license options for each component. The policy owner pins an allowlist when deploying the contract and opens an immutable release manifest. Each component lists alternative SPDX license IDs in preference order. A release clears only when every component has a registered, non-deprecated option allowed by policy.

## Contract and consensus

- `open_release(key, manifest_json)` reserves a unique release key, freezes the manifest and enters `OPEN`.
- `assess(key)` retrieves the [SPDX License List](https://spdx.org/licenses/licenses.json) independently in the leader and validator callbacks. They compare the complete, canonical vector of statuses for the requested IDs. This includes unknown and deprecated IDs and ignores unrelated catalog changes or ordering.
- After agreement, deterministic code selects each component's first passing option or records the complete blocker map. The result is `CLEARED` or `BLOCKED`. Both are terminal. Assessment is owner-only, and source errors or validator disagreement leave the release open.
- `get_release(key)` returns the stored JSON record or an empty string.

The manifest contains declarations provided by the release team. The contract checks those declarations against the SPDX catalog and the pinned team policy. It supports a list of alternative single IDs per component. Compound SPDX expressions, exceptions, ownership claims, dependency discovery and legal interpretation are outside its scope.

## Example

Deploy with `allowed_json = '["MIT","Apache-2.0"]'`. As the deployer, call `open_release("candidate-1", '{"cli":["MIT"],"library":["GPL-2.0","Apache-2.0"]}')`, then `assess("candidate-1")`. Read `get_release("candidate-1")` after finality. The selected license for `library` is Apache-2.0. A library offering just GPL-2.0 and BSD-3-Clause is blocked under that policy.

## Run

```sh
npm ci
npm test
genvm-lint check contracts/license_junction.py
STUDIO_SIGNERS=ephemeral STUDIO_EVIDENCE_PATH=.private/studionet.json npm run live
npm run verify:live
```

The live runner targets only Stable Studionet (61999). It uses temporary wallets funded by the official faucet, signs with zero application value and pays the quoted consensus deposit in test GEN. The read-only verification command checks recorded receipts, deployed source bytes and final contract snapshots.

The read-only verifier defaults to `evidence/studionet.json`. To verify another evidence file with the same schema, run `STUDIO_EVIDENCE_PATH=/path/to/studionet.json npm run verify:live`. For expected failures, the live runner records `expectedError` alongside the observed error. The verifier checks the expected reason against the finalized chain receipt.

## Stable Studionet evidence

Contract: [0x4efe46cd4004E9aa7B75D2356E5Ad03099d5CE36](https://explorer-studio.genlayer.com/address/0x4efe46cd4004E9aa7B75D2356E5Ad03099d5CE36)

| Transaction | Final execution |
| --- | --- |
| [deployment](https://explorer-studio.genlayer.com/tx/0x87a57e4c1858c1d9f1e0a07079804ecf5375647f11dab38103bfb1e92730c2d1) | FINALIZED / SUCCESS |
| [pass-open](https://explorer-studio.genlayer.com/tx/0x8b082e34c5aef3cfb47ec6730e2558b946be5fb304ab6861d71a1b230316d436) | FINALIZED / SUCCESS |
| [unauthorized-assessment](https://explorer-studio.genlayer.com/tx/0xc78ff0df4b262d579982bed932ebc616ba0e4c2d6fd3850c2ffe783a8eb95bb2) | FINALIZED / ERROR (OWNER_REQUIRED) |
| [pass-assess](https://explorer-studio.genlayer.com/tx/0x8f5faad98bba8ce87efd0fded8f0a19eac23625019834f3cf20d55ffa7b09185) | FINALIZED / SUCCESS |
| [duplicate-assessment](https://explorer-studio.genlayer.com/tx/0xb0209218a832684c2e1e91a0be0e7e3bafc139ced99479ef1e569e43b11703e2) | FINALIZED / ERROR (RELEASE_NOT_OPEN) |
| [blocked-open](https://explorer-studio.genlayer.com/tx/0xb2a516a5b4e01ed7f3010de6ec6c711c7aa6be928a8bb1bc869c860482d0e203) | FINALIZED / SUCCESS |
| [blocked-assess](https://explorer-studio.genlayer.com/tx/0x009b3bba89f6b8287425ba96f6359be1b2cd3580ed1168d64029dacc232219ef) | FINALIZED / SUCCESS |

[Receipts and state snapshots](evidence/studionet.json) · [GenVM lint and SDK validation](evidence/genvm-lint.txt)
