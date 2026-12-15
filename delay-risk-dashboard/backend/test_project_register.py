"""Regression tests on synthetic rows: no model file, training, or network needed."""
import importlib.util
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

import pandas as pd
from evidence_coverage import add_evidence_coverage, MISSING_FLAGS


class ProjectRegisterTests(unittest.TestCase):
    def setUp(self):
        rows = []
        for idx, flags in enumerate([(0, 0, 0), ("yes", 0, None), (1, "true", 0), (1, 1, 1)]):
            rows.append({
                "project_id": f"P-{idx}", "quarter": "Q1-2025",
                "region_final": "North", "sector_extracted": "Road",
                "risk_category": "High", "predicted_delay_probability": 0.8 + idx / 100,
                "predicted_delay_pct": 80 + idx,
                "label_confidence_tier": "existing_label",
                **dict(zip(MISSING_FLAGS, flags)),
            })
        self.rows = pd.DataFrame(rows)

    def test_coverage_boundaries_preserve_source_and_prediction(self):
        enriched = add_evidence_coverage(self.rows)
        self.assertEqual(enriched["missing_field_count"].tolist(), [0, 1, 2, 3])
        self.assertEqual(enriched["data_completeness"].tolist(), [
            "Complete Data", "Partial Data", "Partial Data", "Sparse Data",
        ])
        self.assertNotIn("data_completeness", self.rows)
        pd.testing.assert_series_equal(enriched["predicted_delay_probability"],
                                       self.rows["predicted_delay_probability"])
        pd.testing.assert_series_equal(enriched["label_confidence_tier"],
                                       self.rows["label_confidence_tier"])

    def test_existing_register_filters_and_pagination(self):
        # Stub only the inference-module import: this test uses the actual
        # repository query implementation on pre-scored synthetic records.
        stub = types.ModuleType("ml_engine")
        stub.get_ml_engine = lambda: None
        stub.DROP_COLS = []
        with patch.dict(sys.modules, {"ml_engine": stub}):
            spec = importlib.util.spec_from_file_location("_register_test_data_repo", Path(__file__).with_name("data_repo.py"))
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            repo = module.DataRepository.__new__(module.DataRepository)
            repo.infer_df = self.rows
            all_rows = repo.get_projects()
            self.assertEqual(all_rows["total_count"], 4)
            filtered = repo.get_projects(region="North", risk="High",
                confidence_tier="existing_label", data_completeness="Partial Data",
                page=2, page_size=1, sort_order="asc")
            self.assertEqual(filtered["total_count"], 2)
            self.assertEqual(filtered["total_pages"], 2)
            self.assertEqual(filtered["projects"][0]["project_id"], "P-2")
            self.assertEqual(filtered["projects"][0]["missing_field_count"], 2)
            self.assertEqual(repo.get_projects(data_completeness="Sparse Data")["total_count"], 1)
            self.assertEqual(repo.get_projects(confidence_tier="unknown")["total_count"], 0)
            self.assertEqual(repo.get_projects(data_completeness="All")["total_count"], 4)


if __name__ == "__main__":
    unittest.main()
