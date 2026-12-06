# FlopPulse v0.2 — FLOP Testnet Gas Shock Radar, Health Router & ROI Gate

> **Unofficial open-source community tool for FLOP Network (`@flop_labs`).**  
> No token, no fundraising, no wallet custody. Grounded in live public Testnet APIs, Substrate RPC (`runtime 1014047`), and GitHub [`flop-labs/network#1884`](https://github.com/flop-labs/network/issues/1884).

## Why FlopPulse v0.2? / 解决什么痛点？

1. **Runtime `1014047` Gas Shock & Miner Float Radar (`nextFeeMultiplier`)**
   - Queries on-chain `TransactionPayment.NextFeeMultiplier` directly via zero-dependency HTTPS JSON-RPC (`state_getStorage`) on `https://testnet.flop.network`.
   - Computes the live **`1014047` Miner Float Red Line** (`1.3058 × nextFeeMultiplier` FLOP — pre-dispatch `withdraw_fee` guard preventing `1010` miner outages, even though post-dispatch `registerSessionEvidence` is capped at `0.012 FLOP`), plus green/amber/red Agent session windows (`<20×` / `20–150×` / `>150×`) and estimated `openChannel` / `settle` fees.
   - Monitors `broker.testnet.flop.network/v1/models` read-only and explicitly warns operators that free-broker calls earn **0 Agent Vouchers** and keygen has seen `#2976` (`client_address_unknown`) outages.
2. **Aggregated Cryptographic Miner Health Routing (`POST /session/info-proof` + `--via offer`)**
   - Unifies fragmented `#1884` community miner directories (`TensorMesh`, `FlopMesh`, `TrackingPort`, `Tayadesu`, `Collectif FLOP`, `jiweiqi168`).
   - Actively probes public HTTPS endpoints with a fresh 64-char hex challenge against **`POST /session/info-proof`** and verifies `ready === true`, `genesis_hash`, and sr25519 signature presence.
   - Adds 1-click filter chips with live counts for **`Active Offer (--via offer)`** and scarce **`Starter-Safe (<= 1.0 FLOP)`** nodes, generating verified **`@flop-labs/cli@0.11.0`** commands that automatically emit `--via offer` and respect offer `max_duration_seconds <= 600`.
3. **CORS-Safe Static Architecture (GitHub Pages + GitHub Actions)**
   - Zero-dependency Python 3.12 stdlib collector ([`scripts/collect.py`](scripts/collect.py)) runs every 5 minutes via GitHub Actions ([`.github/workflows/collect-snapshot.yml`](.github/workflows/collect-snapshot.yml)), writing strict RFC 8259 JSON (`allow_nan=False`) to `data/snapshot.json` and `docs/data/snapshot.json`.
4. **Live Model Crowding Radar & ROI Gate Calculator v0.2**
   - Visualizes real-time miner distribution across all live Testnet models (`qwen3-8b` crowding vs. `<=5`-miner niches).
   - Mirrors the exact unlock PV multipliers and H100e-weighted formulas of `flop_roi_model.py`, adds the **`Cloud 1x A4000 16GB ($0.17/hr, qwen3-1.7b, 0.15 H100e)`** preset (`@mycndota` Dec 6 field benchmark), updates Owned GPU to `>=16GB NVIDIA Linux`, defaults to the verified **`90`-day** campaign window (expires `2027-02-28 06:51 UTC`), auto-seeds active miners from live telemetry, and includes a **`minEscrow` + `forceAck`** miner protection tip.
5. **Anti-Scam & Miner Phishing Guard v0.2**
   - Verifies domains against [`flop.finance/official/`](https://flop.finance/official/), warns against the 2 unofficial Solana Pump.fun fake `$FLOP` tokens (`HwCG1Jr6RbAVsKX1qTaH6JtFYGeE6zaLd13W44YGpump`, `NyHj4o7zFoLM4ZzH8mYCutrS69SDuJk5LkZY9pHpump`), and flags **third-party order-referral / proxy phishing sites asking miners for private keys**.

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
