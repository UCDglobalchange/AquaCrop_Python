import unittest

import numpy as np

from aquacrop_pipeline.yearly.climate import prepare_year_climate_inputs


class YearlyClimateTest(unittest.TestCase):
    def test_prepares_climate_inputs_and_gdd_for_common_year(self):
        tmin_sum = np.full((3, 366), 273.15 + 8.0)
        tmax_sum = np.full((3, 366), 273.15 + 28.0)
        precp_sum = np.full((3, 366), 1.25)
        ETo_sum = np.full((3, 366), 4.5)

        tmin_sum[0, 0] = 273.15 + 4.0
        tmax_sum[0, 0] = 273.15 + 40.0
        tmin_sum[1, 0] = 273.15 + 9.0
        tmax_sum[1, 0] = 273.15 + 29.0

        result = prepare_year_climate_inputs(
            year=1979,
            planting_date=2,
            tmin_sum=tmin_sum,
            tmax_sum=tmax_sum,
            precp_sum=precp_sum,
            ETo_sum=ETo_sum,
            GDDMethod=2,
            Tupper=30.0,
            Tbase=10.0,
            climate_start_year=1979,
        )

        self.assertEqual(result["day_num_year"], 365)
        self.assertEqual(len(result["Tmin"]), 730)
        self.assertEqual(len(result["Tmax"]), 730)
        self.assertEqual(len(result["Precp"]), 365)
        self.assertEqual(len(result["ETo"]), 365)
        self.assertEqual(result["Tmin"][0], 4.0)
        self.assertEqual(result["Tmax"][0], 40.0)
        self.assertEqual(result["Tmin"][365], 9.0)
        self.assertEqual(result["Tmax"][365], 29.0)

        expected_first_full_gdd = ((10.0 + 28.0) / 2) - 10.0
        self.assertEqual(result["GDD_daily"][0], expected_first_full_gdd)
        self.assertEqual(result["GDD"][0], expected_first_full_gdd)

    def test_gdd_method_three_only_clips_tmin_above_upper_bound(self):
        tmin_sum = np.full((3, 366), 273.15 + 5.0)
        tmax_sum = np.full((3, 366), 273.15 + 20.0)
        precp_sum = np.zeros((3, 366))
        ETo_sum = np.zeros((3, 366))

        result = prepare_year_climate_inputs(
            year=1979,
            planting_date=1,
            tmin_sum=tmin_sum,
            tmax_sum=tmax_sum,
            precp_sum=precp_sum,
            ETo_sum=ETo_sum,
            GDDMethod=3,
            Tupper=30.0,
            Tbase=10.0,
            climate_start_year=1979,
        )

        self.assertEqual(result["GDD_daily"][0], 2.5)
        self.assertEqual(result["GDD"][0], 2.5)

    def test_rejects_year_before_configured_climate_start_year(self):
        tmin_sum = np.full((3, 366), 273.15 + 5.0)
        tmax_sum = np.full((3, 366), 273.15 + 20.0)
        precp_sum = np.zeros((3, 366))
        ETo_sum = np.zeros((3, 366))

        with self.assertRaisesRegex(ValueError, "climate_start_year=2000"):
            prepare_year_climate_inputs(
                year=1999,
                planting_date=1,
                tmin_sum=tmin_sum,
                tmax_sum=tmax_sum,
                precp_sum=precp_sum,
                ETo_sum=ETo_sum,
                GDDMethod=3,
                Tupper=30.0,
                Tbase=10.0,
                climate_start_year=2000,
            )

    def test_rejects_missing_next_year_climate_data(self):
        tmin_sum = np.full((2, 366), 273.15 + 5.0)
        tmax_sum = np.full((2, 366), 273.15 + 20.0)
        precp_sum = np.zeros((2, 366))
        ETo_sum = np.zeros((2, 366))

        with self.assertRaisesRegex(ValueError, "continuous"):
            prepare_year_climate_inputs(
                year=2001,
                planting_date=1,
                tmin_sum=tmin_sum,
                tmax_sum=tmax_sum,
                precp_sum=precp_sum,
                ETo_sum=ETo_sum,
                GDDMethod=3,
                Tupper=30.0,
                Tbase=10.0,
                climate_start_year=2000,
            )


if __name__ == "__main__":
    unittest.main()
