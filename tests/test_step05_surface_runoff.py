import unittest
import warnings

import numpy as np
import pandas as pd

from aquacrop_pipeline.daily.context import DailyContext
from aquacrop_pipeline.daily.state import DailyState
from aquacrop_pipeline.daily.step05_surface_runoff import run


class SoilProfile:
    def __init__(self):
        self.dzsum = pd.Series([0.1, 0.2])
        self.th_WP = pd.Series([0.1, 0.1])
        self.th_FC = pd.Series([0.3, 0.3])

    def copy(self, deep=True):
        copied = SoilProfile()
        copied.dzsum = self.dzsum.copy(deep=deep)
        copied.th_WP = self.th_WP.copy(deep=deep)
        copied.th_FC = self.th_FC.copy(deep=deep)
        return copied


class Step05SurfaceRunoffTest(unittest.TestCase):
    def test_small_precipitation_infiltrates_without_runoff(self):
        state = DailyState(values={})
        context = DailyContext(
            day_num_year=1,
            values={
                "FieldMngt_SRinhb": False,
                "FieldMngt_Bunds": False,
                "Management_BundHeight": 0,
                "Precp": np.array([2.0]),
                "day": 1,
                "CN": 72.0,
                "Management_CNcorrection": 0,
                "Soil_AdjCN": False,
                "Z_profile": pd.DataFrame(
                    {
                        "dzsum": [0.1, 0.2],
                        "th_WP": [0.1, 0.1],
                        "th_FC": [0.3, 0.3],
                    }
                ),
            },
        )

        run(state, context)

        self.assertEqual(state.values["Runoff"], 0)
        self.assertEqual(state.values["Infl"], 2.0)
        self.assertEqual(state.values["DaysSubmerged"], 0)

    def test_large_precipitation_partitions_runoff_and_infiltration(self):
        state = DailyState(values={})
        context = DailyContext(
            day_num_year=1,
            values={
                "FieldMngt_SRinhb": False,
                "FieldMngt_Bunds": False,
                "Management_BundHeight": 0,
                "Precp": np.array([80.0]),
                "day": 1,
                "CN": 72.0,
                "Management_CNcorrection": 0,
                "Soil_AdjCN": False,
                "Z_profile": SoilProfile(),
            },
        )
        s_value = 254 * (100 / 72.0 - 1)
        term = 80.0 - ((5 / 100) * s_value)
        runoff = (term**2) / (80.0 + (1 - (5 / 100)) * s_value)

        run(state, context)

        self.assertAlmostEqual(state.values["Runoff"], runoff)
        self.assertAlmostEqual(state.values["Infl"], 80.0 - runoff)

    def test_bunds_prevent_surface_runoff(self):
        state = DailyState(values={})
        context = DailyContext(
            day_num_year=1,
            values={
                "FieldMngt_SRinhb": False,
                "FieldMngt_Bunds": True,
                "Management_BundHeight": 0.1,
                "Precp": np.array([80.0]),
                "day": 1,
                "CN": 72.0,
                "Management_CNcorrection": 0,
                "Soil_AdjCN": False,
                "Z_profile": SoilProfile(),
            },
        )

        run(state, context)

        self.assertEqual(state.values["Runoff"], 0)
        self.assertEqual(state.values["Infl"], 80.0)

    def test_adjusted_curve_number_does_not_use_chained_assignment(self):
        state = DailyState(values={"Compartment_WaterContent": np.array([0.2, 0.2])})
        context = DailyContext(
            day_num_year=1,
            values={
                "FieldMngt_SRinhb": False,
                "FieldMngt_Bunds": False,
                "Management_BundHeight": 0,
                "Precp": np.array([20.0]),
                "day": 1,
                "CN": 72.0,
                "Management_CNcorrection": 0,
                "Soil_AdjCN": True,
                "Z_profile": pd.DataFrame(
                    {
                        "dzsum": [0.1, 0.2],
                        "th_WP": [0.1, 0.1],
                        "th_FC": [0.3, 0.3],
                    }
                ),
                "Soil_zCN": 0.15,
                "Soil_nComp": 2,
            },
        )

        with warnings.catch_warnings():
            warnings.simplefilter("error", Warning)
            warnings.simplefilter("error", FutureWarning)
            run(state, context)

        self.assertIn("Runoff", state.values)


if __name__ == "__main__":
    unittest.main()
