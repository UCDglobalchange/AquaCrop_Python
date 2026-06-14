import unittest

import numpy as np

from aquacrop_pipeline.daily.context import DailyContext
from aquacrop_pipeline.daily.outputs import DailyOutputs
from aquacrop_pipeline.daily.state import DailyState
from aquacrop_pipeline.daily.step13_transpiration import run


class Step13TranspirationTest(unittest.TestCase):
    def test_resets_transpiration_outside_growing_season_and_preserves_existing_coefficients(self):
        state = DailyState(
            values={
                "growing_season": False,
                "Tr": 3.0,
                "TrAct": 2.5,
                "TrPot0": 4.0,
                "TrPot_NS": 3.5,
                "IrrNet": 8.0,
                "Irr_net_cum": 10.0,
                "SumWaBal_Tpot": 100.0,
                "SumWaBal_Tact": 80.0,
                "Kctrx_NS": 1.1,
                "KsCold": 0.9,
            }
        )
        context = DailyContext(day_num_year=1, values={"day": 1})
        outputs = DailyOutputs(values={"TrPot0_sum": np.zeros(1)})

        run(state, context, outputs)

        self.assertEqual(state.values["TrAct"], 0)
        self.assertEqual(state.values["TrPot0"], 0)
        self.assertEqual(state.values["TrPot_NS"], 0)
        self.assertEqual(state.values["IrrNet"], 0)
        self.assertEqual(state.values["Irr_net_cum"], 0)
        self.assertEqual(state.values["Tr_pot_irri"], 0)
        self.assertEqual(state.values["Tr"], 0)
        self.assertEqual(state.values["SumWaBal_Tpot"], 100.0)
        self.assertEqual(state.values["SumWaBal_Tact"], 80.0)
        self.assertEqual(state.values["Kctrx_NS"], 1.1)
        self.assertEqual(state.values["KsCold"], 0.9)


if __name__ == "__main__":
    unittest.main()
