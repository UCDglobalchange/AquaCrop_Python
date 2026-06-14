import tempfile
import unittest
from pathlib import Path

import pandas as pd

from aquacrop_pipeline.outputs import build_final_yield_dataframe
from aquacrop_pipeline.outputs import write_final_yield_csv


class OutputsTest(unittest.TestCase):
    def test_builds_final_yield_dataframe(self):
        df = build_final_yield_dataframe("A", [2000, 2001], [1.2, 1.4])

        self.assertEqual(df.to_dict("list"), {
            "location_index": ["A", "A"],
            "year": [2000, 2001],
            "yield": [1.2, 1.4],
        })

    def test_writes_final_yield_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "Final_yield.csv"
            write_final_yield_csv("A", [2000], [1.2], path)

            df = pd.read_csv(path)
            self.assertEqual(df.to_dict("list"), {
                "location_index": ["A"],
                "year": [2000],
                "yield": [1.2],
            })


if __name__ == "__main__":
    unittest.main()
