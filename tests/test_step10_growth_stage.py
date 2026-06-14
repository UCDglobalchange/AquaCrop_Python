import unittest

from aquacrop_pipeline.daily.context import DailyContext
from aquacrop_pipeline.daily.state import DailyState
from aquacrop_pipeline.daily.step10_growth_stage import run


class Step10GrowthStageTest(unittest.TestCase):
    def test_updates_growth_stage_during_growing_season(self):
        calls = []

        def growth_stage(tadj, gdd_canopy_10pct, gdd_max_canopy, GDDays_ToSenescence):
            calls.append((tadj, gdd_canopy_10pct, gdd_max_canopy, GDDays_ToSenescence))
            return 3

        state = DailyState(
            values={
                "growing_season": True,
                "GDD_now": 120.0,
                "Delayed_GDDays": 15.0,
            }
        )
        context = DailyContext(
            day_num_year=1,
            values={
                "growth_stage": growth_stage,
                "GDD_Canopy10pct": 50.0,
                "GDDays_ToMaxCanopy": 220.0,
                "GDDays_ToSenescence": 900.0,
            },
        )

        run(state, context)

        self.assertEqual(state.values["GrowthStage"], 3)
        self.assertEqual(calls, [(105.0, 50.0, 220.0, 900.0)])

    def test_sets_growth_stage_to_zero_outside_growing_season(self):
        def growth_stage(*args):
            raise AssertionError("growth_stage should not be called")

        state = DailyState(values={"growing_season": False})
        context = DailyContext(
            day_num_year=1,
            values={
                "growth_stage": growth_stage,
                "GDD_Canopy10pct": 50.0,
                "GDDays_ToMaxCanopy": 220.0,
                "GDDays_ToSenescence": 900.0,
            },
        )

        run(state, context)

        self.assertEqual(state.values["GrowthStage"], 0)


if __name__ == "__main__":
    unittest.main()
