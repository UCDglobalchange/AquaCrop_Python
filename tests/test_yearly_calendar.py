import unittest

import numpy as np

from aquacrop_pipeline.yearly.calendar import prepare_year_calendar_parameters


def first_day_exceed_threshold(cum_gdd, threshold):
    idx = np.where(cum_gdd > threshold)[0]
    if idx.size == 0:
        return len(cum_gdd) + 1
    return int(idx[0]) + 1


class YearlyCalendarTest(unittest.TestCase):
    def test_prepares_calendar_parameters_for_flowering_year(self):
        gdd = np.arange(10.0, 310.0, 10.0)

        result = prepare_year_calendar_parameters(
            GDD=gdd,
            GDDays_ToEmergence=20.0,
            GDDays_ToSenescence=220.0,
            GDDays_ToMaturity=260.0,
            GDDays_ToFlowering=100.0,
            GDDLengthFlowering=40.0,
            GDDays_YieldFormation=60.0,
            crop_determinacy=1,
            CropType=2,
            DaysYieldFormation_default=30,
            CCo=0.01,
            CCx=0.9,
            CGC=0.012,
            first_day_exceed_threshold=first_day_exceed_threshold,
        )

        self.assertEqual(result["gdd_len"], len(gdd))
        self.assertEqual(result["cd_sentinel"], len(gdd) + 1)
        self.assertEqual(result["DaysToEmergence"], 3)
        self.assertEqual(result["DaysToSenescence"], 23)
        self.assertEqual(result["DaysToMaturity"], 27)
        self.assertEqual(result["DaysToFlowering"], 11)
        self.assertEqual(result["DaysYieldFormation"], 6)
        self.assertEqual(result["GDDays_ToFloweringEnd"], 150.0)
        self.assertEqual(result["DaysToFloweringEnd"], 15)
        self.assertEqual(result["DaysLengthFlowering"], 4)
        self.assertEqual(result["GDDays_FinalCCx"], 120)
        self.assertEqual(result["DaysFinalCCx"], 13)
        self.assertEqual(result["GDDays_ToHIo"], 160.0)
        self.assertEqual(result["DaysToHIo"], 17)
        self.assertEqual(
            result["DaysToMaxCanopy"],
            first_day_exceed_threshold(gdd, result["GDDays_ToMaxCanopy"]),
        )

    def test_uses_sentinel_when_flowering_never_occurs(self):
        gdd = np.arange(5.0, 55.0, 5.0)

        result = prepare_year_calendar_parameters(
            GDD=gdd,
            GDDays_ToEmergence=10.0,
            GDDays_ToSenescence=40.0,
            GDDays_ToMaturity=45.0,
            GDDays_ToFlowering=200.0,
            GDDLengthFlowering=30.0,
            GDDays_YieldFormation=50.0,
            crop_determinacy=0,
            CropType=2,
            DaysYieldFormation_default=22,
            CCo=0.01,
            CCx=0.9,
            CGC=0.012,
            first_day_exceed_threshold=first_day_exceed_threshold,
        )

        self.assertEqual(result["DaysToFlowering"], len(gdd) + 1)
        self.assertEqual(result["DaysYieldFormation"], 22)
        self.assertEqual(result["DaysToFloweringEnd"], len(gdd) + 1)
        self.assertEqual(result["DaysLengthFlowering"], 0)


if __name__ == "__main__":
    unittest.main()
