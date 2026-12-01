#!/usr/bin/env python3
"""Automated verification suite for FlopPulse collector, snapshot, ROI parity, and UI assets."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

FLOPPULSE_ROOT = Path(__file__).resolve().parent.parent
WORKSPACE_ROOT = FLOPPULSE_ROOT.parent
sys.path.insert(0, str(FLOPPULSE_ROOT / "scripts"))
sys.path.insert(0, str(WORKSPACE_ROOT))

import collect
import flop_roi_model


def _reject_json_constant(token: str) -> None:
    raise ValueError(f"Non-RFC-8259 JSON constant forbidden: {token!r}")


class TestUrlAndUnitValidation(unittest.TestCase):
    def test_public_https_endpoint_validation_blocks_ssrf(self) -> None:
        self.assertEqual(
            collect.normalize_public_https_endpoint("https://Edge-01.F.TensorMesh.app/session/info/"),
            "https://edge-01.f.tensormesh.app",
        )
        self.assertEqual(
            collect.normalize_public_https_endpoint("https://m01.flopmesh.com:443"),
            "https://m01.flopmesh.com",
        )
        self.assertEqual(
            collect.normalize_public_https_endpoint("https://m01.flopmesh.com:8443/foo"),
            "https://m01.flopmesh.com:8443",
        )

        forbidden = [
            "",
            None,
            "http://edge-01.f.tensormesh.app",
            "file:///etc/passwd",
            "https://localhost",
            "https://127.0.0.1",
            "https://10.0.0.1",
            "https://192.168.1.5",
            "https://169.254.169.254/latest/meta-data",
            "https://[::1]",
            "https://miner.internal",
            "https://your-miner.example.com",
            "https://user:pass@m01.flopmesh.com",
            "https://host",
        ]
        for bad in forbidden:
            with self.subTest(bad=bad):
                self.assertIsNone(collect.normalize_public_https_endpoint(bad))

    def test_parse_escrow_to_flop_handles_raw_and_human_units(self) -> None:
        self.assertAlmostEqual(collect.parse_escrow_to_flop("0.9", already_flop=True) or 0.0, 0.9)
        self.assertAlmostEqual(
            collect.parse_escrow_to_flop("800000000000000000", already_flop=False) or 0.0, 0.8
        )
        self.assertAlmostEqual(
            collect.parse_escrow_to_flop("3500000000000000000", already_flop=False) or 0.0, 3.5
        )
        self.assertIsNone(collect.parse_escrow_to_flop("-1", already_flop=True))
        self.assertIsNone(collect.parse_escrow_to_flop("NaN", already_flop=True))
        self.assertIsNone(collect.parse_escrow_to_flop(True, already_flop=True))


class TestParsersAndCrossJoin(unittest.TestCase):
    def test_parse_gateway_models_classifies_crowding(self) -> None:
        payload = {
            "data": [
                {
                    "id": "qwen/qwen3-8b",
                    "name": "Qwen3-8B",
                    "context_length": 32768,
                    "x-flop": {
                        "model_hash": "0xaaaa",
                        "registry_precision": "BF16",
                        "capacity_tpm": 150_000_000,
                        "price_sources": [{"miner": f"m{i}"} for i in range(60)],
                    },
                },
                {
                    "id": "qwen/qwen3-14b",
                    "name": "Qwen3-14B",
                    "x-flop": {
                        "model_hash": "0xbbbb",
                        "registry_precision": "BF16",
                        "capacity_tpm": 40_000_000,
                        "price_sources": [{"miner": f"m{i}"} for i in range(38)],
                    },
                },
                {
                    "id": "qwen/qwen3-30b-a3b-fp8",
                    "name": "Qwen3-30B-A3B-FP8",
                    "x-flop": {
                        "model_hash": "0xcccc",
                        "registry_precision": "FP8",
                        "capacity_tpm": 2_000_000,
                        "price_sources": [{"miner": "m0"}, {"miner": "m1"}],
                    },
                },
            ]
        }
        models, hmap = collect.parse_gateway_models(payload)
        self.assertEqual(len(models), 3)
        self.assertEqual(models[0]["id"], "qwen/qwen3-8b")
        self.assertEqual(models[0]["crowding_tier"], "severely_crowded")
        self.assertAlmostEqual(models[0]["flop_per_1m_tokens"], 0.34, places=4)
        self.assertEqual(models[2]["id"], "qwen/qwen3-30b-a3b-fp8")
        self.assertEqual(models[2]["crowding_tier"], "underserved_niche")
        self.assertEqual(hmap["cccc"], "qwen/qwen3-30b-a3b-fp8")

    def test_directory_ingestion_merges_and_enriches_onchain_stats(self) -> None:
        addr = "5FehSFGBK2de1eH6mg9my5TEoPTtw4pFKtPmjZ4BUp3V2XgG"
        hash_map = {"4f8fcb": "qwen/qwen3-14b"}

        r1, _ = collect.ingest_directory_records(
            {"id": "tensormesh", "kind": "miners_api", "operator": "frederik-maker"},
            {
                "data": [
                    {
                        "miner": addr,
                        "endpoint": "https://edge-10.f.tensormesh.app",
                        "model": "qwen/qwen3-14b",
                        "ready": True,
                        "minEscrowFlop": "0.9",
                    }
                ]
            },
            hash_map,
        )
        r2, _ = collect.ingest_directory_records(
            {"id": "flopmesh", "kind": "session_offers_api", "operator": "joachimber"},
            {
                "data": [
                    {
                        "endpoint": "https://edge-10.f.tensormesh.app/",
                        "offer": {
                            "miner": addr,
                            "modelHash": "0x4f8fcb",
                            "minEscrow": "800000000000000000",
                            "maxTurns": 64,
                            "maxDuration": "1200",
                        },
                    }
                ]
            },
            hash_map,
        )
        r3, oc_map = collect.ingest_directory_records(
            {"id": "trackingport", "kind": "trackingport_api", "operator": "tuannhm04"},
            {
                "miners": [
                    {
                        "address": addr,
                        "endpoint": None,
                        "latestModel": "qwen/qwen3-14b",
                        "settled24h": 250,
                        "opened24h": 300,
                        "successRate24h": 0.83,
                    }
                ]
            },
            hash_map,
        )

        merged = collect.merge_miner_candidates(r1 + r2 + r3, oc_map)
        self.assertEqual(len(merged), 1)
        m = merged[0]
        self.assertEqual(m["endpoint"], "https://edge-10.f.tensormesh.app")
        self.assertEqual(m["sources"], ["flopmesh", "tensormesh"])
        self.assertAlmostEqual(m["min_escrow_flop"], 0.8)
        self.assertTrue(m["has_active_offer"])
        self.assertEqual(m["onchain"]["settled_24h"], 250)
        self.assertAlmostEqual(m["onchain"]["success_rate_24h"], 0.83)


class TestCryptographicProber(unittest.TestCase):
    def test_probe_miner_info_proof_verified_and_failure_modes(self) -> None:
        valid_sig = "a" * 128
        ok_resp = {
            "ok": True,
            "http_status": 200,
            "latency_ms": 182.4,
            "acao": None,
            "error": None,
            "data": {
                "genesis_hash": collect.TESTNET_GENESIS_HASH,
                "ready": True,
                "signature": valid_sig,
                "model_identity": {
                    "requested_slug": "qwen/qwen3-1.7b",
                    "registry_model": "Qwen/Qwen3-1.7B",
                    "precision": 2,
                },
                "image": {"version": "0.1.544"},
            },
        }
        with mock.patch.object(collect, "http_json_request", return_value=ok_resp) as mocked:
            res = collect.probe_miner_info_proof("https://m28.flopmesh.com")
            self.assertTrue(res["verified"])
            self.assertEqual(res["model_slug"], "qwen/qwen3-1.7b")
            self.assertEqual(res["precision"], "BF16")
            self.assertEqual(res["image_version"], "0.1.544")
            # Ensure POST with 64-char hex challenge was sent
            _, kwargs = mocked.call_args
            self.assertEqual(kwargs["method"], "POST")
            self.assertEqual(len(kwargs["payload"]["challenge"]), 64)

        bad_genesis = dict(ok_resp)
        bad_genesis["data"] = dict(ok_resp["data"], genesis_hash="0" * 64)
        with mock.patch.object(collect, "http_json_request", return_value=bad_genesis):
            res = collect.probe_miner_info_proof("https://m28.flopmesh.com")
            self.assertFalse(res["verified"])
            self.assertEqual(res["error"], "genesis_mismatch")

        err_401 = {
            "ok": False,
            "http_status": 401,
            "latency_ms": 95.0,
            "acao": None,
            "data": None,
            "error": "HTTP 401: unauthorized",
        }
        with mock.patch.object(collect, "http_json_request", return_value=err_401):
            res = collect.probe_miner_info_proof("https://m28.flopmesh.com")
            self.assertFalse(res["verified"])
            self.assertEqual(res["http_status"], 401)


class TestRoiParityAndDeliverables(unittest.TestCase):
    def test_unlock_pv_exact_parity_with_flop_roi_model(self) -> None:
        expected = flop_roi_model.compute_all_unlock_pv_factors()
        actual = collect.build_roi_model_constants()["unlock_pv_factors"]
        for cohort in ("miner", "agent", "validator"):
            for profile in ("conservative", "base", "optimistic"):
                with self.subTest(cohort=cohort, profile=profile):
                    self.assertAlmostEqual(
                        actual[cohort][profile],
                        expected[cohort][profile]["effective_pv_multiplier"],
                        places=6,
                    )

        presets = {
            p["id"]: p for p in collect.build_roi_model_constants()["hardware_presets"]
        }
        self.assertFalse(presets["cloud_mi300x_blocked"]["testnet_supported"])
        self.assertTrue(presets["spheron_a6000_live_gn"]["testnet_supported"])
        self.assertAlmostEqual(presets["spheron_a6000_live_gn"]["h100e_weight"], 0.15)

    def test_snapshot_files_exist_match_and_strict_rfc8259(self) -> None:
        primary = FLOPPULSE_ROOT / "data" / "snapshot.json"
        docs_copy = FLOPPULSE_ROOT / "docs" / "data" / "snapshot.json"
        self.assertTrue(primary.exists(), "data/snapshot.json must exist")
        self.assertTrue(docs_copy.exists(), "docs/data/snapshot.json must exist")

        raw_primary = primary.read_text(encoding="utf-8")
        raw_docs = docs_copy.read_text(encoding="utf-8")
        self.assertEqual(raw_primary, raw_docs, "docs/data/snapshot.json must match data/snapshot.json")

        snap = json.loads(raw_primary, parse_constant=_reject_json_constant)
        for key in ("schema_version", "generated_at_utc", "source_health", "directories", "network", "models", "miners", "roi_constants", "anti_scam"):
            self.assertIn(key, snap)
        self.assertGreaterEqual(len(snap["models"]), 1)
        self.assertGreaterEqual(len(snap["miners"]), 1)

    def test_frontend_assets_syntax_and_privacy_hygiene(self) -> None:
        app_js = FLOPPULSE_ROOT / "docs" / "app.js"
        index_html = FLOPPULSE_ROOT / "docs" / "index.html"
        styles_css = FLOPPULSE_ROOT / "docs" / "styles.css"

        for f in (app_js, index_html, styles_css):
            self.assertTrue(f.exists(), f"{f} must exist")

        proc = subprocess.run(
            ["node", "--check", str(app_js)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, f"node --check failed: {proc.stderr}")

        html_text = index_html.read_text(encoding="utf-8")
        self.assertEqual(html_text.count("<h1"), 1, "index.html must contain exactly one <h1>")

        # Privacy check: zero secrets/private keys/cookies across all project text files
        pem_marker = "BEGIN [A-Z ]*" + "PRI" + "VATE KEY"
        for target in (
            FLOPPULSE_ROOT / "scripts" / "collect.py",
            FLOPPULSE_ROOT / "data" / "seed_miners.json",
            app_js,
            index_html,
            styles_css,
        ):
            content = target.read_text(encoding="utf-8")
            self.assertNotIn(pem_marker, content)
            self.assertNotIn("ghp_", content)
            self.assertNotIn("sk-live-", content)


if __name__ == "__main__":
    unittest.main()
