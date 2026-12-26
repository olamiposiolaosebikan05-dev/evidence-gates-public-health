# Evidence Gates: Public Health

A Knolo Lane 3 educational knowledge pack and verification demo for aggregate public-health evidence. It separates retrieval integrity from the truth and interpretation of an underlying source. No patient data, clinical decisions, or field validation is included.

## Quick start

Requirements: Node 24, Python 3, npm. The pinned third-party toolchain install requires network access; all retrieval and replay after installation take place locally.

```sh
cd knolo_root_review/exact
npm ci --ignore-scripts --no-audit --no-fund
python query.py node_modules/.bin fresh-receipts
node_modules/.bin/knolo receipt verify receipts_v2/reporting-gate.json --pack image/skills.v5
node_modules/.bin/knolo receipt cite receipts_v2/reporting-gate.json --pack image/skills.v5
cd ../..
python knolo_guard_0330/verify_saved.py
cd knolo_guard_0330
python -m unittest -q test_review_gateway
```

More advanced frozen experiments: see [guard and review workflow](knolo_guard_0330/README.md) for the exact installation path and reproduction commands.

## What was tested

- 18-chunk, 22,238-byte Knowledge Image, SHA-256 `1e0f443d69866569fe5ccc2c74372e22d55d85ef0af1fda919646ae6f655a0a0`; stateRoot `sha256-e4b006e84d00c7e80a8ee8fbb33e01ea9bbf1b112434cb31adf20f3644ec434d`.
- Eight tagged retrievals, eight recorded and replayed verified portable receipts, eight citation pointers. A changed image is rejected. Natural-language probe top1 7/8, any returned 8/8.
- On 65 frozen fictional questions: baseline 35/65, guarded 45/65. On a separate 48-question set: baseline 29/48, revised guard 33/48. There were 160 actual MCP queries across these two evaluations. The revised guard still misroutes unsupported questions and abstains on some supported questions. It is not a production semantic router.
- Review gateway tests include 10,000 invalid-operation cases. Three scripted reviews made three real MCP retrievals with export, verify and cite. No human reviewer or clinical use is claimed.

[Pack sources and details](knolo_root_review/exact/README.md) · [Recorded benchmark and explicit review](knolo_guard_0330/README.md) · [Challenge issue](https://github.com/HiveForensics-AI/knolo-core/issues/294)

**AI assistance:** ChatGPT generated and tested the original pack and code using the public Knolo toolchain. All worked examples and queries are fictional; the pack is educational and not medical advice. The citations link to external source works, not a redistribution of those source works.
