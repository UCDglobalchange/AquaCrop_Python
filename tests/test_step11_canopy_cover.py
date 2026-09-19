import unittest

import numpy as np

from aquacrop_pipeline.daily.context import DailyContext
from aquacrop_pipeline.daily.outputs import DailyOutputs
from aquacrop_pipeline.daily.state import DailyState
from aquacrop_pipeline.daily.step11_canopy_cover import run


class Step11CanopyCoverTest(unittest.TestCase):
    def test_uses_saved_tmp_tcc_when_potential_canopy_enters_senescence(self):
        decline_calls = []

        def root_zone_wc(*_args):
            return (0, 0.1, 0.1, 1.0, 1.0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)

        def water_stress(*_args):
            return (np.ones(5),)

        def growth(CCo, ccx, cgc, dt):
            CCiActual = CCo * np.exp(cgc * dt)
            return min(CCiActual, ccx)

        def decline(ccx, CCo, cdc, cgc, dt, GDDays_ToSenescence, GDDays_ToEmergence):
            decline_calls.append(dt)
            return 0.4

        state = DailyState(
            values={
                "growing_season": True,
                "day": 1,
                "CCiActual": 0.1,
                "CC_Adjusted": 0.1,
                "CC_NoWaterStress": 0.5,
                "CC_Adjusted_NoWaterStress": 0.4,
                "CCx_w_ns": 0.5,
                "CCx_Adjusted_NoWaterStress": 0.5,
                "CCx_Adjusted": 0.5,
                "CCxWithered": 0.5,
                "Zr": 1.0,
                "Compartment_WaterContent": np.array([0.25]),
                "GDD_now": 1000.0,
                "Delayed_GDDays": 0.0,
                "DAP": 0,
                "No_More_Crop": True,
                "CCo_Adjusted": 0.01,
                "Protected_Seed": False,
                "TimeEarlySenescence": 0.0,
                "crop_dead": False,
                "CCx_early_sen": 0.0,
                "EvapLimitON": False,
                "SumEToStress": 0.0,
                "tmp_tCC": 830.0,
                "harvest_date": 2,
                "CC_after_harvest": 0.0,
            }
        )
        context = DailyContext(
            day_num_year=1,
            values={
                "ETo": np.array([5.0]),
                "Z_profile": object(),
                "Soil_top_layer": 0,
                "RootMin": 0.1,
                "AnaeroPoint": 5.0,
                "root_zone_WC": root_zone_wc,
                "water_stress": water_stress,
                "crop_p_up": np.array([0.2, 0.2, 0.2, 0.2]),
                "crop_p_lo": np.array([0.8, 0.8, 0.8, 0.8]),
                "f_ETadj": 1.0,
                "beta": 1.0,
                "fshape_w": np.ones(4),
                "GDD_daily": np.array([10.0]),
                "DaysToEmergence": 1,
                "CCo": 0.01,
                "CCx": 0.9,
                "CGC": 0.01,
                "GDDays_ToEmergence": 50.0,
                "GDDays_ToMaxCanopy": 300.0,
                "GDDays_ToSenescence": 900.0,
                "GDDays_ToMaturity": 1200.0,
                "GDDays_FinalCCx": 800.0,
                "CDC": 0.005,
                "CC_development_growth": growth,
                "CC_development_decline": decline,
                "adjust_CCx": lambda *_args: 0.8,
                "cc_required_time": lambda *_args: 1.0,
                "LengthCanopyDecline": lambda *_args: 100.0,
                "update_CCx_CDC": lambda *_args: (0.8, 0.005),
                "SumEToDelaySenescence": 100.0,
                "CC_dormant": 0.0,
                "CCiActual_sum": np.zeros(2),
            },
        )
        outputs = DailyOutputs(
            values={
                "CGCadj_sum": np.zeros(1),
                "CCxWithered_sum": np.zeros(1),
                "CCx_Adjusted_sum": np.zeros(1),
            }
        )

        run(state, context, outputs)

        self.assertEqual(decline_calls, [830.0])
        self.assertEqual(state.values["tmp_tCC"], 830.0)

    def test_resets_canopy_cover_outside_growing_season_and_records_outputs(self):
        state = DailyState(
            values={
                "growing_season": False,
                "day": 6,
                "harvest_date": 5,
                "CC_after_harvest": 0.3,
                "CCiActual": 0.45,
                "CC_Adjusted": 0.4,
                "CC_NoWaterStress": 0.5,
                "CC_Adjusted_NoWaterStress": 0.45,
                "CCx_w_ns": 0.8,
                "CCx_Adjusted_NoWaterStress": 0.7,
                "CCx_Adjusted": 0.6,
                "CCxWithered": 0.9,
            }
        )
        context = DailyContext(
            day_num_year=6,
            values={
                "ETo": np.array([1, 1, 1, 1, 1, 1], dtype=float),
                "CCiActual_sum": np.array([0, 0, 0, 0.35, 0, 0], dtype=float),
            }
        )
        outputs = DailyOutputs(
            values={
                "CCxWithered_sum": np.zeros(6),
                "CCx_Adjusted_sum": np.zeros(6),
            }
        )

        run(state, context, outputs)

        self.assertEqual(state.values["CCiActual"], 0)
        self.assertEqual(state.values["CC_Adjusted"], 0)
        self.assertEqual(state.values["CC_NoWaterStress"], 0)
        self.assertEqual(state.values["CC_Adjusted_NoWaterStress"], 0)
        self.assertEqual(state.values["CCx_w_ns"], 0)
        self.assertEqual(state.values["CCx_Adjusted_NoWaterStress"], 0)
        self.assertEqual(state.values["CCx_Adjusted"], 0)
        self.assertEqual(state.values["CCxWithered"], 0)
        self.assertEqual(outputs.values["CCxWithered_sum"][5], 0)
        self.assertEqual(outputs.values["CCx_Adjusted_sum"][5], 0)


if __name__ == "__main__":
    unittest.main()
