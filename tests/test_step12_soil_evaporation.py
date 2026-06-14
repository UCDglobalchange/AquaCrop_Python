import unittest

import numpy as np

from aquacrop_pipeline.daily.context import DailyContext
from aquacrop_pipeline.daily.state import DailyState
from aquacrop_pipeline.daily.step12_soil_evaporation import run


class Step12SoilEvaporationTest(unittest.TestCase):
    def test_evaporates_from_surface_storage_before_soil_extraction(self):
        state = DailyState(
            values={
                "day": 1,
                "DAP": -1,
                "ETo_today": 2.0,
                "surface_storage": 2.0,
                "EvapWCsurf": 0.0,
                "Wstage2": 0.0,
                "EvapZ": 0.1,
                "Evap_stage2": True,
                "Compartment_WaterContent": np.array([0.25]),
                "Irr": 0.0,
                "IrrMethod": 1,
                "Infl": 0.0,
                "CCiActual": 0.0,
                "CC_Adjusted": 0.0,
                "CCxWithered": 0.0,
                "CCx_Adjusted": 0.0,
                "EvapLimitON": False,
            }
        )
        context = DailyContext(
            day_num_year=1,
            values={
                "Precp": np.array([0.0]),
                "Kex": 0.5,
                "FieldMngt_Mulch": False,
                "f_Mulch": 0.0,
                "Pct_Mulch": 0.0,
                "Wet_surf": 100.0,
                "REW": 5.0,
                "EvapZmin": 0.1,
                "EvapZmax": 0.2,
                "Evap_time_steps": 1,
                "Wrel_evapZ_expand": 0.5,
                "f_k_evp": 1.0,
                "GDD": np.array([0.0]),
                "GDD_daily": np.array([0.0]),
                "DelayedDays": 0,
                "DaysToEmergence": 5,
                "DaysToMaturity": 100,
                "DaysToSenescence": 50,
                "CCEffectEvapLate": 0.0,
                "calculate_DAP": lambda *args: 0,
                "Evap_layer_WC": lambda *args: (10.0, 8.0, 3.0, 1.0, 8.0),
                "Z_profile": None,
            },
        )

        run(state, context)

        self.assertEqual(state.values["EAct"], 1.0)
        self.assertEqual(state.values["surface_storage"], 1.0)
        np.testing.assert_array_equal(state.values["Compartment_WaterContent"], np.array([0.25]))


if __name__ == "__main__":
    unittest.main()
