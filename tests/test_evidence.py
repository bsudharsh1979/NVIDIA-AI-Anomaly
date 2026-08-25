from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "services" / "twin-engine"))

from twin_engine import TwinControls, run_twin
from twin_engine.state import EvidenceType


def test_expected_vs_simulated_labels():
    s = run_twin(TwinControls(scenario="autoencoder", params={"pct_anomalies": 0.01}))
    assert s.evidence_type is EvidenceType.SIMULATED_RESULT
    # Course narrative ~0.004 vs ~0.05 is EXPECTED_RESULT when quoted from Lab 2, not this object
    assert "educational" in s.notes.lower() or "Lab 2" in s.notes
