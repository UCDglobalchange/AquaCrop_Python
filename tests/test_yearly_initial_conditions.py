import unittest

import numpy as np

from aquacrop_pipeline.yearly.initial_conditions import initialize_year_state_values
from aquacrop_pipeline.yearly.initial_conditions import initialize_year_output_arrays


class YearlyInitialConditionsTest(unittest.TestCase):
    def test_initializes_year_output_arrays(self):
        outputs = initialize_year_output_arrays(day_num_year=3, soil_compartments=12)

        one_dimensional = (
            "CCiActual_sum",
            "CC_NoWaterStress_sum",
            "B_sum",
            "HI_sum",
            "Yield_sum",
            "Zr_sum",
            "Tr_sum",
            "EvaP_sum",
            "TimeEarlySenescence_sum",
            "Tr_ratio_sum",
            "Kctrx_sum",
            "Wr_sum",
            "CCxSFCD_sum",
            "WS_sen_sum",
            "day_tmp_sum",
            "B_NS_sum",
            "f_pre_sum",
            "HImult_sum",
            "CGCadj_sum",
            "TrPot0_sum",
            "CCxWithered_sum",
            "CCx_Adjusted_sum",
            "DelayedDays_sum",
            "DayLastCut_sum",
        )
        for name in one_dimensional:
            self.assertEqual(outputs[name].shape, (3,), name)
            np.testing.assert_array_equal(outputs[name], np.zeros(3))

        self.assertEqual(outputs["Compartment_WaterContent_sum"].shape, (3, 12))
        self.assertEqual(outputs["Fluxout_sum"].shape, (3, 12))
        np.testing.assert_array_equal(outputs["Compartment_WaterContent_sum"], np.zeros((3, 12)))
        np.testing.assert_array_equal(outputs["Fluxout_sum"], np.zeros((3, 12)))

    def test_initializes_year_state_values(self):
        state = initialize_year_state_values(CCo=0.012, CCx=0.88)

        expected = {
            "S_cor": 0,
            "germination": False,
            "crop_dead": False,
            "crop_mature": False,
            "No_More_Crop": False,
            "Tr_pot_irri": 0,
            "Delayed_GDDays": 0,
            "DelayedDays": 0,
            "CCxWithered": 0,
            "SumEToStress": 0,
            "SumWaBal_Tpot": 0,
            "SumWaBal_Tact": 0,
            "CC_dormant": 0.05,
            "SumEToDelaySenescence": 50,
            "DayLastCut": 0,
            "CCo_Adjusted": 0.012,
            "TimeEarlySenescence": 0,
            "EvapLimitON": False,
            "EvapZmin": 0.15,
            "EvapZmax": 0.3,
            "Kex": 1.1,
            "Evap_time_steps": 20,
            "Wrel_evapZ_expand": 0.4,
            "f_k_evp": 4,
            "day_submerged": 0,
            "aer_days": 0,
            "age_days": 0,
            "age_days_ns": 0,
            "f_a_Tr": 1,
            "TrColdStress": True,
            "GDD_lo": 0,
            "Days_aer_lag": 3,
            "B": 0,
            "B_NS": 0,
            "Yield": 0,
            "harvest_index": 0,
            "harvest_index_adj": 0,
            "Pre_Adj": False,
            "f_post": 1,
            "f_pre": 1,
            "ScorAT1": 0,
            "ScorAT2": 0,
            "fpost_upp": 1,
            "fpost_dwn": 1,
        }
        self.assertEqual(state, expected)


if __name__ == "__main__":
    unittest.main()
