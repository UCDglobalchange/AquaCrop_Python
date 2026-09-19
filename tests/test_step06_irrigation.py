import unittest

import numpy as np

from aquacrop_pipeline.daily.context import DailyContext
from aquacrop_pipeline.daily.state import DailyState
from aquacrop_pipeline.daily.step06_irrigation import run


def root_zone_wc(*args):
    return (
        100.0,  # RootZoneWC_Actual
        12.0,  # Dr_Zt
        20.0,  # Dr_Rz
        80.0,  # TAW_Zt
        100.0,  # TAW_Rz
        0.32,  # thRZ_Act
        0.45,  # thRZ_S
        0.30,  # thRZ_FC
        0.12,  # thRZ_WP
        0.06,  # thRZ_Dry
        0.40,  # thRZ_Aer
        None,
        None,
        None,
        None,
        None,
    )


class Step06IrrigationTest(unittest.TestCase):
    def test_rainfed_growing_season_sets_irrigation_to_zero_and_updates_water_terms(self):
        state = DailyState(
            values={
                "growing_season": True,
                "Zr": 0.5,
                "Compartment_WaterContent": np.array([0.25, 0.26]),
                "GDD_now": 100.0,
                "Delayed_GDDays": 10.0,
                "DAP": 5,
                "Tr_pot_irri": 2.0,
                "EPot": 1.0,
                "Runoff": 0.5,
                "IrrMethod": 0,
                "Irr_cum": 7.0,
            }
        )
        context = DailyContext(
            day_num_year=1,
            values={
                "root_zone_WC": root_zone_wc,
                "Z_profile": object(),
                "Soil_top_layer": 0.1,
                "RootMin": 0.1,
                "AnaeroPoint": 5.0,
                "Precp": np.array([0, 0, 0, 0, 0, 3.0]),
                "day": 6,
                "growth_stage": lambda *args: 2,
                "GDD_Canopy10pct": 50.0,
                "GDDays_ToMaxCanopy": 200.0,
                "GDDays_ToSenescence": 800.0,
                "MaxIrrSeason": 100.0,
            },
        )

        run(state, context)

        self.assertEqual(state.values["Irr"], 0)
        self.assertEqual(state.values["Irr_cum"], 7.0)
        self.assertAlmostEqual(state.values["Depletion"], 20.0 + 2.0 + 1.0 - 3.0 + 0.5 - 10.0)
        self.assertEqual(state.values["TAW"], 100.0)

    def test_non_growing_season_resets_irrigation_terms(self):
        state = DailyState(
            values={
                "growing_season": False,
                "Irr_cum": 7.0,
            }
        )
        context = DailyContext(day_num_year=1)

        run(state, context)

        self.assertEqual(state.values["Irr"], 0)
        self.assertEqual(state.values["Irr_cum"], 0)
        self.assertEqual(state.values["Depletion"], 0)
        self.assertEqual(state.values["TAW"], 0)


if __name__ == "__main__":
    unittest.main()
