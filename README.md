# FlopPulse — FLOP Testnet Aggregated Telemetry, Health Router & ROI Gate

> **Unofficial open-source community tool for FLOP Network (`@flop_labs`).**  
> No token, no fundraising, no wallet custody. Grounded in live public Testnet APIs and GitHub [`flop-labs/network#1884`](https://github.com/flop-labs/network/issues/1884).

## Why FlopPulse? / 解决什么痛点？

1. **Aggregated Cryptographic Miner Health Routing (`POST /session/info-proof`)**
   - Unifies fragmented `#1884` community miner directories (`TensorMesh`, `FlopMesh`, `TrackingPort`, `Tayadesu`, `Collectif FLOP`, `jiweiqi168`).
   - Actively probes every public HTTPS endpoint using a fresh 64-char hex challenge against **`POST /session/info-proof`** (anonymous `GET /session/info` returns `HTTP 401`) and verifies `ready === true`, `genesis_hash`, and sr25519 signature presence.
   - Cross-joins 24h on-chain settlement success rates (`settled24h / opened24h`) and flags **D-0403 starter-safe (`minEscrow <= 0.9 FLOP`)** miners so new `1.0 FLOP` faucet wallets avoid first-tx deadlocks.
   - Generates verified 1-click **`flop --network testnet session run`** commands (`@flop-labs/cli@0.10.5`).
2. **CORS-Safe Static Architecture (GitHub Pages + GitHub Actions)**
   - While `gateway.testnet.flop.network/v1/models` returns `Access-Control-Allow-Origin: *` (browser-refreshable directly), miner `POST /session/info-proof` endpoints and `testnet.flopscan.io/api/stats` do not return CORS headers.
   - A zero-dependency Python 3 stdlib collector ([`scripts/collect.py`](scripts/collect.py)) runs every 5 minutes via GitHub Actions ([`.github/workflows/collect-snapshot.yml`](.github/workflows/collect-snapshot.yml)), writing a static RFC 8259 JSON snapshot to `docs/data/snapshot.json`.
3. **8-Model Crowding Live Radar**
   - Visualizes real-time miner distribution across all 8 Testnet models, highlighting default crowding (`qwen/qwen3-8b`) vs. underserved niche pools (`qwen/qwen3-30b-a3b-fp8`, `qwen/qwen2.5-coder-7b-instruct`, `qwen/qwen2.5-14b-instruct`).
4. **Unlock-Adjusted GPU Rent vs. Voucher ROI Gate & Agent Pool Simulator**
   - Mirrors the exact unlock PV multipliers and H100e-weighted formulas of `flop_roi_model.py`, operationalizing `@mycndota`'s automated rent-vs-voucher gate (`GO >= 1.5x`, `HOLD`, `NO_GO`) and explicitly flagging `AMD MI300X` as ROCm-blocked on Testnet.
5. **Anti-Scam Domain & Contract Verifier**
   - Verifies domains against [`flop.finance/official/`](https://flop.finance/official/) and warns against known unofficial Solana Pump.fun fake `$FLOP` tokens (`HwCG1Jr6RbAVsKX1qTaH6JtFYGeE6zaLd13W44YGpump`, `NyHj4o7zFoLM4ZzH8mYCutrS69SDuJk5LkZY9pHpump`).

---

## Quick Start (Local)

```bash
# 1. Collect a fresh live snapshot & probe all discovered community miners (Python 3.12 stdlib only)
python3 scripts/collect.py --max-probes 150 --probe-workers 24

# 2. Run automated test suite & linter
ruff check scripts/collect.py tests/test_floppulse.py
pytest -v tests/test_floppulse.py

# 3. Preview the static site locally
python3 -m http.server 8080 --directory docs
```

## Deploy to GitHub Pages (Zero Cost / 免运维部署)

1. Push this directory as a GitHub repository.
2. In **Settings → Pages**, set **Source** to **Deploy from a branch** → branch `main`, folder **`/docs`**.
3. In **Settings → Actions → General**, ensure workflow permissions allow **Read and write permissions** so [`.github/workflows/collect-snapshot.yml`](.github/workflows/collect-snapshot.yml) can commit updated snapshots every 5 minutes.

## Adding a Community Miner or Directory

Add your public HTTPS endpoint or directory API to [`data/seed_miners.json`](data/seed_miners.json) via Pull Request. The collector enforces strict SSRF hygiene (`https://` public hostnames only) and automatically verifies your node via `POST /session/info-proof`.
