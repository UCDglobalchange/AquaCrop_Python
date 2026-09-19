import unittest

import numpy as np

from aquacrop_pipeline.daily.context import DailyContext
from aquacrop_pipeline.daily.state import DailyState
from aquacrop_pipeline.daily.step17_harvest_index import run


def root_zone_wc(*args):
    return (
        100.0,
        10.0,
        20.0,
        80.0,
        100.0,
        None,
        None,
        None,
        None,
        None,
        None,
        None,
        None,
        None,
        None,
        None,
    )


class Step17HarvestIndexTest(unittest.TestCase):
    def test_resets_harvest_index_outside_growing_season(self):
        state = DailyState(
            values={
                "growing_season": False,
                "harvest_index": 0.3,
                "harvest_index_adj": 0.2,
            }
        )
        context = DailyContext(day_num_year=1)

        run(state, context)

        self.assertEqual(state.values["harvest_index"], 0)
        self.assertEqual(state.values["harvest_index_adj"], 0)

    def test_keeps_previous_adjusted_hi_before_yield_formation(self):
        state = DailyState(
            values={
                "growing_season": True,
                "harvest_index": 0.1,
                "harvest_index_adj": 0.08,
                "Pre_Adj": False,
                "HIref": 0.25,
                "DAP": 20,
                "DelayedDays": 0,
                "YieldForm": False,
                "f_pre": 1.0,
                "f_post": 1.0,
                "f_pol": 0.0,
                "ScorAT1": 0.0,
                "ScorAT2": 0.0,
                "fpost_upp": 1.0,
                "fpost_dwn": 1.0,
                "CCiActual": 0.4,
                "B": 100.0,
                "B_NS": 100.0,
                "Compartment_WaterContent": np.array([0.25]),
                "TimeEarlySenescence": 0.0,
            }
        )
        context = DailyContext(
            day_num_year=1,
            values={
                "Tmin": np.array([10.0]),
                "Tmax": np.array([25.0]),
                "day": 1,
                "root_zone_WC": root_zone_wc,
                "Z_profile": object(),
                "Zr": 0.5,
                "Soil_top_layer": 0.1,
                "RootMin": 0.1,
                "AnaeroPoint": 5.0,
                "crop_p_up": np.array([0.2, 0.3, 0.4, 0.5]),
                "crop_p_lo": np.array([1.0, 1.0, 1.0, 1.0]),
                "f_ETadj": 1.0,
                "beta": 12.0,
                "fshape_w": np.array([1.0, 1.0, 1.0, 1.0]),
                "ETo_today": 5.0,
                "water_stress": lambda *args: (np.array([1.0, 1.0, 1.0, 1.0, 1.0]), None),
                "temperature_stress": lambda *args: 1.0,
                "CropTcold": 8.0,
                "CropTheat": 35.0,
                "PollinationTempRange": 5.0,
                "DaysToFlowering": 50,
                "CropType": 2,
                "dHI_anthe": 0.0,
                "HIadj_pre_anthe": lambda *args: 1.0,
                "DaysLengthFlowering": 15,
                "PercCCxHIfinal": 0.05,
                "fExcess": 0.0,
                "HIadj_pol": lambda *args: 1.0,
                "HIo": 0.5,
                "HIadj_post_anthe": lambda *args: (0.0, 0.0, 1.0, 1.0, 1.0),
                "DaysToSenescence": 100,
                "crop_determinacy": True,
                "HI_aCoeff": 0.0,
                "HI_bCoeff": 0.0,
                "DaysYieldFormation": 30,
                "DHImax": 15.0,
            },
        )

        run(state, context)

        self.assertEqual(state.values["harvest_index"], 0.25)
        self.assertEqual(state.values["harvest_index_adj"], 0.08)


if __name__ == "__main__":
    unittest.main()
