"""Self-contained evaluator smoke test for MARG using the sample_data/ package.

Usage (from repository root d:/MARG.io):
    python docs/hackathon-dossier/06_evaluator_testing_kit/run_evaluator_smoke_test.py
"""
import json
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SAMPLE = HERE / "sample_data"


def main():
    with tempfile.TemporaryDirectory() as tmpdir:
        os.environ["MARG_MODE"] = "local"
        os.environ["MARG_DATA_DIR"] = tmpdir
        os.environ["MARG_SEED_DEMO"] = "0"
        sys.path.insert(0, str(ROOT / "backend"))

        from fastapi.testclient import TestClient
        from marg import api

        client = TestClient(api.app)

        # 1. Health check
        health = client.get("/health")
        assert health.status_code == 200, health.text

        # 2. Create evaluation project
        proj_resp = client.post(
            "/api/v1/projects",
            json={
                "name": "NHAI Evaluator Verification Run",
                "highway": "NH 48",
                "package": "EVAL-01",
                "manifest": ["schedule", "drawing", "boq", "alignment", "report"],
            },
        )
        assert proj_resp.status_code == 201, proj_resp.text
        pid = proj_resp.json()["id"]

        # 3. Activate SPAN, WIDTH, and BOQ comparison rules (draft -> active)
        proj = client.get(f"/api/v1/projects/{pid}").json()
        for rule in proj["rules"]:
            if rule["state"] == "draft":
                r = client.post(
                    f"/api/v1/projects/{pid}/rules/{rule['id']}/approve",
                    json={"reason": "Evaluator test activation"},
                )
                assert r.status_code == 200, r.text
        for spec in [
            {"title": "Schedule span reconciliation", "operator": "compare", "field": "span_m", "tolerance": "0.10", "severity": "Major", "basis": "Schedule vs GAD consistency"},
            {"title": "Schedule width reconciliation", "operator": "compare", "field": "width_m", "tolerance": "0.10", "severity": "Major", "basis": "Schedule vs GAD consistency"},
        ]:
            dr = client.post(f"/api/v1/projects/{pid}/rules", json=spec)
            assert dr.status_code == 201, dr.text
            ar = client.post(
                f"/api/v1/projects/{pid}/rules/{dr.json()['id']}/approve",
                json={"reason": "Evaluator comparison rule"},
            )
            assert ar.status_code == 200, ar.text

        # 4. Upload Revision 1 sample package
        uploads = [
            ("01_structure_schedule.csv", "schedule"),
            ("02_gad_bridge_register.csv", "drawing"),
            ("04_boq_with_discrepancy.csv", "boq"),
            ("09_alignment.geojson", "alignment"),
        ]
        gad_source_id = None
        for fname, role in uploads:
            resp = client.post(
                f"/api/v1/projects/{pid}/uploads",
                data={"role": role},
                files=[("files", (fname, (SAMPLE / fname).read_bytes(), "text/plain"))],
            )
            assert resp.status_code == 201, resp.text
            if fname == "02_gad_bridge_register.csv":
                gad_source_id = resp.json()["sources"][0]["id"]

        # 5. Inspect Revision 1 observations & abstentions
        obs_r1 = client.get(f"/api/v1/projects/{pid}/observations").json()["data"]
        b07_obs = next(o for o in obs_r1 if o["check"]["asset"] == "design:B-07" and o["check"]["rule"] != "COVERAGE")
        b07_detail = client.get(f"/api/v1/projects/{pid}/observations/{b07_obs['id']}").json()
        assert "|30" in b07_detail["check"]["trace"] and "5 m" in b07_detail["check"]["trace"], b07_detail

        # Record officer decision on B-07
        dec = client.post(
            f"/api/v1/projects/{pid}/observations/{b07_obs['id']}/decisions",
            json={"action": "confirmed", "reason": "Confirmed 5 m span discrepancy via evaluator smoke test.", "version": b07_detail["version"]},
        )
        assert dec.status_code == 200, dec.text

        # Check B-14 abstention
        proj_r1 = client.get(f"/api/v1/projects/{pid}").json()
        b14_checks = [c for c in proj_r1["checks"] if c["asset"] == "design:B-14" and c["category"] == "schedule vs drawing"]
        assert b14_checks and b14_checks[0]["outcome"] == "insufficient_evidence", b14_checks

        # 6. Upload Revision 2 replacement GAD (fixes B-07 from 25 m -> 30 m)
        rev2 = client.post(
            f"/api/v1/projects/{pid}/uploads",
            data={"role": "drawing", "supersedes": gad_source_id},
            files=[("files", ("03_revised_gad_register.csv", (SAMPLE / "03_revised_gad_register.csv").read_bytes(), "text/csv"))],
        )
        assert rev2.status_code == 201, rev2.text

        b07_after = client.get(f"/api/v1/projects/{pid}/observations/{b07_obs['id']}").json()
        assert b07_after["current"] is False and b07_after["revalidation"] == "pass" and b07_after["can_resolve"] is True, b07_after

        # 7. Export review JSON & facts CSV
        rev_json = client.get(f"/api/v1/projects/{pid}/exports/review")
        facts_csv = client.get(f"/api/v1/projects/{pid}/exports/facts")
        assert rev_json.status_code == 200 and facts_csv.status_code == 200

        summary = {
            "status": "PASS",
            "revision_1_observations": len(obs_r1),
            "b07_r1_trace": b07_detail["check"]["trace"],
            "b14_outcome": b14_checks[0]["outcome"],
            "e02_boq_fail_present": any(o["check"]["asset"] and "E-02" in o["check"]["asset"] for o in obs_r1),
            "b07_r2_revalidation": b07_after["revalidation"],
            "b07_r2_can_resolve": b07_after["can_resolve"],
            "analytics": client.get(f"/api/v1/projects/{pid}/analytics").json(),
        }
        print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
