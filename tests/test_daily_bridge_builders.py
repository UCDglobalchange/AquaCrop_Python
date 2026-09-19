import unittest

import numpy as np

from aquacrop_pipeline.daily.bridge_builders import build_step01_groundwater_adjustment_call
from aquacrop_pipeline.daily.bridge_builders import build_step02_root_development_call
from aquacrop_pipeline.daily.bridge_builders import build_step03_pre_irrigation_call
from aquacrop_pipeline.daily.bridge_builders import build_step04_drainage_call
from aquacrop_pipeline.daily.bridge_builders import build_step05_surface_runoff_call
from aquacrop_pipeline.daily.bridge_builders import build_step06_irrigation_call
from aquacrop_pipeline.daily.bridge_builders import build_step07_infiltration_call
from aquacrop_pipeline.daily.bridge_builders import build_step08_capillary_rise_call
from aquacrop_pipeline.daily.bridge_builders import build_step09_germination_call
from aquacrop_pipeline.daily.bridge_builders import build_step10_growth_stage_call
from aquacrop_pipeline.daily.bridge_builders import build_step11_canopy_cover_call
from aquacrop_pipeline.daily.bridge_builders import build_step12_soil_evaporation_call
from aquacrop_pipeline.daily.bridge_builders import build_step13_transpiration_call
from aquacrop_pipeline.daily.bridge_builders import build_step14_groundwater_inflow_call
from aquacrop_pipeline.daily.bridge_builders import build_step15_reference_harvest_index_call
from aquacrop_pipeline.daily.bridge_builders import build_step16_biomass_accumulation_call
from aquacrop_pipeline.daily.bridge_builders import build_step17_harvest_index_call
from aquacrop_pipeline.daily.bridge_builders import build_finalize_day_call
from aquacrop_pipeline.daily.context import DailyContext
from aquacrop_pipeline.daily.outputs import DailyOutputs
from aquacrop_pipeline.daily.state import DailyState


class SoilProfile:
    def __init__(self):
        self.th_SAT = np.array([0.45, 0.46, 0.47])
        self.th_FC = np.array([0.30, 0.40, 0.50])
        self.th_WP = np.array([0.10, 0.10, 0.30])
        self.zMid = np.array([0.05, 0.15, 0.25])
        self.Layer = np.array([1, 1, 1])
        self.dz = np.array([0.1, 0.1, 0.1])
        self.dzsum = np.array([0.1, 0.2, 0.3])
        self.Pene = np.array([100.0, 100.0, 100.0])

    def copy(self, deep=True):
        return self


class DailyBridgeBuildersTest(unittest.TestCase):
    def test_step01_builder_updates_shared_variables(self):
        variables = {
            "water_table": False,
            "Z_profile": SoilProfile(),
            "Compartment_WaterContent": np.array([0.10, 0.20, 0.30]),
            "dz_num": 2,
            "z_WT": 0.12,
            "dz": [0.1, 0.1],
        }

        call = build_step01_groundwater_adjustment_call(
            variables,
            day=1,
            state=DailyState(),
            context=DailyContext(day_num_year=1),
            outputs=DailyOutputs(),
        )

        self.assertEqual(call.module_name, "step01_groundwater_adjustment")

        call.run()

        np.testing.assert_allclose(variables["Compartment_WaterContent"], np.array([0.10, 0.20, 0.30]))
        np.testing.assert_allclose(variables["th_FC_adj"], np.array([0.30, 0.40, 0.50]))

    def test_step01_builder_derives_dz_from_soil_profile(self):
        variables = {
            "water_table": False,
            "Z_profile": SoilProfile(),
            "Compartment_WaterContent": np.array([0.10, 0.20, 0.30]),
            "dz_num": 2,
            "z_WT": 0.12,
        }

        call = build_step01_groundwater_adjustment_call(
            variables,
            day=1,
            state=DailyState(),
            context=DailyContext(day_num_year=1),
            outputs=DailyOutputs(),
        )

        call.run()

        np.testing.assert_allclose(variables["th_FC_adj"], np.array([0.30, 0.40, 0.50]))

    def test_step02_builder_updates_root_variables(self):
        variables = {
            "growing_season": True,
            "day": 120,
            "planting_date": 120,
            "DAP": 0,
            "Delayed_GDDays": 0.0,
            "Zr": 0.0,
            "Tr_ratio": 1.0,
            "CCiActual": 0.0,
            "CC_NoWaterStress": 0.0,
            "germination": False,
            "SumWaBal_Tpot": 0.0,
            "SumWaBal_Tact": 0.0,
            "Compartment_WaterContent": np.array([0.30, 0.30]),
            "GDD": np.array([15.0]),
            "GDD_daily": np.array([15.0]),
            "RootMin": 0.10,
            "Pct_z_starting": 0.7,
            "half_GDDays_ToEmergence": 5.0,
            "GDDays_ToMaxRooting": 100.0,
            "RootMax": 1.0,
            "RootShape": 2.0,
            "Z_profile": SoilProfile(),
            "Soil_nLayer": 1,
            "fshape_root_ws": -6.0,
            "P_up_stomata": 0.5,
            "KsShapeFactor_Stomata": 1.0,
            "SxTop": 0.04,
            "SxBot": 0.02,
            "water_table": False,
            "z_WT": 1.5,
        }

        call = build_step02_root_development_call(
            variables,
            day=120,
            state=DailyState(),
            context=DailyContext(day_num_year=1),
            outputs=DailyOutputs(),
        )

        self.assertEqual(call.module_name, "step02_root_development")

        call.run()

        self.assertEqual(variables["GDD_now"], 15.0)
        self.assertEqual(variables["Zr"], 0.10)
        self.assertEqual(variables["S_cor"], 1)

    def test_step03_builder_updates_pre_irrigation_variables(self):
        variables = {
            "growing_season": True,
            "IrrMethod": 4,
            "DAP": 0,
            "Zr": 0.25,
            "Compartment_WaterContent": np.array([0.20, 0.36, 0.10]),
            "RootMin": 0.10,
            "Z_profile": SoilProfile(),
            "NetIrrSMT": 50,
            "crop_p_up": np.array([0.0, 0.5, 0.0, 0.0]),
            "PreIrr": False,
        }

        call = build_step03_pre_irrigation_call(
            variables,
            day=120,
            state=DailyState(),
            context=DailyContext(day_num_year=1),
            outputs=DailyOutputs(),
        )

        self.assertEqual(call.module_name, "step03_pre_irrigation")

        call.run()

        self.assertAlmostEqual(variables["PreIrr_amount"], 5.0)
        self.assertAlmostEqual(variables["Compartment_WaterContent"][0], 0.25)
        self.assertAlmostEqual(variables["Compartment_WaterContent"][1], 0.36)
        self.assertAlmostEqual(variables["Compartment_WaterContent"][2], 0.10)
        self.assertFalse(variables["PreIrr"])

    def test_step04_builder_updates_drainage_variables_and_output(self):
        variables = {
            "Compartment_WaterContent": np.array([0.40]),
            "th_FC_adj": np.array([0.30]),
            "Z_profile": SoilProfile(),
            "roundc_int32": round,
        }
        variables["Z_profile"].th_SAT = np.array([0.50])
        variables["Z_profile"].th_FC = np.array([0.30])
        variables["Z_profile"].dz = np.array([0.10])
        variables["Z_profile"].dzsum = np.array([0.10])
        variables["Z_profile"].Ksat = np.array([100.0])
        outputs = DailyOutputs(values={"Fluxout_sum": np.zeros((1, 1))})

        call = build_step04_drainage_call(
            variables,
            day=1,
            state=DailyState(),
            context=DailyContext(day_num_year=1),
            outputs=outputs,
        )

        self.assertEqual(call.module_name, "step04_drainage")

        call.run()

        self.assertIn("DeepPerc", variables)
        self.assertIn("FluxOut", variables)
        self.assertIn("tau", variables)
        np.testing.assert_allclose(outputs.values["Fluxout_sum"][0], variables["FluxOut"])

    def test_step05_builder_updates_surface_runoff_variables(self):
        variables = {
            "Compartment_WaterContent": np.array([0.30]),
            "FieldMngt_SRinhb": False,
            "FieldMngt_Bunds": False,
            "Management_BundHeight": 0.0,
            "Precp": np.array([2.0]),
            "CN": 72.0,
            "Management_CNcorrection": 0,
            "Soil_AdjCN": False,
            "Z_profile": SoilProfile(),
            "Soil_zCN": 0.3,
            "Soil_nComp": 1,
            "DaysSubmerged": 3,
        }

        call = build_step05_surface_runoff_call(
            variables,
            day=1,
            state=DailyState(),
            context=DailyContext(day_num_year=1),
            outputs=DailyOutputs(),
        )

        self.assertEqual(call.module_name, "step05_surface_runoff")

        call.run()

        self.assertEqual(variables["Runoff"], 0)
        self.assertEqual(variables["Infl"], 2.0)
        self.assertEqual(variables["DaysSubmerged"], 0)

    def test_step06_builder_updates_irrigation_variables(self):
        def root_zone_wc(*args):
            return (
                100.0,
                12.0,
                20.0,
                80.0,
                100.0,
                0.32,
                0.45,
                0.30,
                0.12,
                0.06,
                0.40,
                None,
                None,
                None,
                None,
                None,
            )

        variables = {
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
            "root_zone_WC": root_zone_wc,
            "Z_profile": object(),
            "Soil_top_layer": 0.1,
            "RootMin": 0.1,
            "AnaeroPoint": 5.0,
            "Precp": np.array([0, 0, 0, 0, 0, 3.0]),
            "growth_stage": lambda *args: 2,
            "GDD_Canopy10pct": 50.0,
            "GDDays_ToMaxCanopy": 200.0,
            "GDDays_ToSenescence": 800.0,
            "Irr_efficiency": 70.0,
            "MaxIrr": 40.0,
            "MaxIrrSeason": 100.0,
            "Irr_Schedule": np.zeros(10),
            "GrowthStage": 0,
        }

        call = build_step06_irrigation_call(
            variables,
            day=6,
            state=DailyState(),
            context=DailyContext(day_num_year=1),
            outputs=DailyOutputs(),
        )

        self.assertEqual(call.module_name, "step06_irrigation")

        call.run()

        self.assertEqual(variables["Irr"], 0)
        self.assertEqual(variables["Irr_cum"], 7.0)
        self.assertAlmostEqual(variables["Depletion"], 20.0 + 2.0 + 1.0 - 3.0 + 0.5 - 10.0)
        self.assertEqual(variables["TAW"], 100.0)
        self.assertEqual(variables["GrowthStage"], 2)

    def test_step07_builder_updates_infiltration_variables_and_output(self):
        profile = SoilProfile()
        profile.Ksat = np.array([100.0])
        profile.th_SAT = np.array([0.50])
        profile.th_FC = np.array([0.30])
        profile.dz = np.array([0.10])
        variables = {
            "surface_storage": 0.0,
            "Compartment_WaterContent": np.array([0.30]),
            "Infl": 10.0,
            "growing_season": False,
            "Irr": 0.0,
            "Runoff": 0.0,
            "DeepPerc": 1.0,
            "FluxOut": np.array([0.0]),
            "tau": np.array([0.3]),
            "th_FC_adj": np.array([0.30]),
            "Z_profile": profile,
            "FieldMngt_Bunds": False,
            "Management_BundHeight": 0.0,
            "Irr_efficiency": 100.0,
            "Soil_nComp": 1,
        }
        outputs = DailyOutputs(values={"Fluxout_sum": np.zeros((1, 1))})

        call = build_step07_infiltration_call(
            variables,
            day=1,
            state=DailyState(),
            context=DailyContext(day_num_year=1),
            outputs=outputs,
        )

        self.assertEqual(call.module_name, "step07_infiltration")

        call.run()

        self.assertGreater(variables["Compartment_WaterContent"][0], 0.30)
        self.assertGreaterEqual(variables["DeepPerc"], 1.0)
        self.assertLessEqual(variables["Infl"], 10.0)
        np.testing.assert_allclose(outputs.values["Fluxout_sum"][0], variables["FluxOut"])

    def test_step08_builder_updates_capillary_rise_variables(self):
        profile = SoilProfile()
        profile.dz = np.array([0.10])
        profile.dzsum = np.array([0.10])
        profile.zMid = np.array([0.05])
        profile.Ksat = np.array([100.0])
        profile.th_WP = np.array([0.10])
        profile.th_FC = np.array([0.30])
        variables = {
            "water_table": True,
            "Compartment_WaterContent": np.array([0.20]),
            "CrTot": 0.0,
            "FluxOut": np.array([0.0]),
            "Z_profile": profile,
            "z_WT": 0.06,
            "Soil_CRa": np.array([1.0]),
            "Soil_CRb": np.array([np.log(0.01)]),
            "CR_power_x": 1.0,
            "th_FC_adj": np.array([0.30]),
        }

        call = build_step08_capillary_rise_call(
            variables,
            day=1,
            state=DailyState(),
            context=DailyContext(day_num_year=1),
            outputs=DailyOutputs(),
        )

        self.assertEqual(call.module_name, "step08_capillary_rise")

        call.run()

        self.assertAlmostEqual(variables["CrTot"], 0.5)
        np.testing.assert_allclose(variables["Compartment_WaterContent"], np.array([0.205]))

    def test_step08_builder_defaults_missing_capillary_rise_total_to_zero(self):
        profile = SoilProfile()
        profile.dz = np.array([0.10])
        profile.dzsum = np.array([0.10])
        profile.zMid = np.array([0.05])
        profile.Ksat = np.array([100.0])
        profile.th_WP = np.array([0.10])
        profile.th_FC = np.array([0.30])
        variables = {
            "water_table": False,
            "Compartment_WaterContent": np.array([0.20]),
            "FluxOut": np.array([0.0]),
            "Z_profile": profile,
            "z_WT": 0.06,
            "Soil_CRa": np.array([1.0]),
            "Soil_CRb": np.array([np.log(0.01)]),
            "CR_power_x": 1.0,
            "th_FC_adj": np.array([0.30]),
        }

        call = build_step08_capillary_rise_call(
            variables,
            day=1,
            state=DailyState(),
            context=DailyContext(day_num_year=1),
            outputs=DailyOutputs(),
        )

        call.run()

        self.assertEqual(variables["CrTot"], 0)

    def test_step09_builder_updates_germination_variables_and_output(self):
        variables = {
            "growing_season": True,
            "germination": False,
            "Delayed_GDDays": 5.0,
            "DelayedDays": 2,
            "Compartment_WaterContent": np.array([0.11, 0.11, 0.11]),
            "DAP": 0,
            "Protected_Seed": True,
            "Z_profile": SoilProfile(),
            "RootMin": 0.1,
            "WC_Germ_Thr": 0.2,
            "Seedling": False,
            "GDD_daily": np.array([12.0]),
        }
        outputs = DailyOutputs(values={"DelayedDays_sum": np.zeros(1)})

        call = build_step09_germination_call(
            variables,
            day=1,
            state=DailyState(),
            context=DailyContext(day_num_year=1),
            outputs=outputs,
        )

        self.assertEqual(call.module_name, "step09_germination")

        call.run()

        self.assertFalse(variables["germination"])
        self.assertFalse(variables["Protected_Seed"])
        self.assertEqual(variables["Delayed_GDDays"], 17.0)
        self.assertEqual(variables["DelayedDays"], 3)
        self.assertEqual(outputs.values["DelayedDays_sum"][0], 3)

    def test_step10_builder_updates_growth_stage(self):
        calls = []

        def growth_stage(*args):
            calls.append(args)
            return 3

        variables = {
            "growing_season": True,
            "GDD_now": 120.0,
            "Delayed_GDDays": 15.0,
            "growth_stage": growth_stage,
            "GDD_Canopy10pct": 50.0,
            "GDDays_ToMaxCanopy": 220.0,
            "GDDays_ToSenescence": 900.0,
        }

        call = build_step10_growth_stage_call(
            variables,
            day=1,
            state=DailyState(),
            context=DailyContext(day_num_year=1),
            outputs=DailyOutputs(),
        )

        self.assertEqual(call.module_name, "step10_growth_stage")

        call.run()

        self.assertEqual(variables["GrowthStage"], 3)
        self.assertEqual(calls, [(105.0, 50.0, 220.0, 900.0)])

    def test_step11_builder_updates_canopy_variables_and_outputs(self):
        variables = {
            "growing_season": False,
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
            "ETo": np.ones(6),
            "CCiActual_sum": np.array([0, 0, 0, 0.35, 0, 0], dtype=float),
        }
        outputs = DailyOutputs(
            values={
                "CGCadj_sum": np.zeros(6),
                "CCxWithered_sum": np.zeros(6),
                "CCx_Adjusted_sum": np.zeros(6),
            }
        )

        call = build_step11_canopy_cover_call(
            variables,
            day=6,
            state=DailyState(),
            context=DailyContext(day_num_year=6),
            outputs=outputs,
        )

        self.assertEqual(call.module_name, "step11_canopy_cover")

        call.run()

        self.assertEqual(variables["CCiActual"], 0)
        self.assertEqual(variables["CC_Adjusted"], 0)
        self.assertEqual(variables["CC_NoWaterStress"], 0)
        self.assertEqual(variables["CC_Adjusted_NoWaterStress"], 0)
        self.assertEqual(variables["CCx_w_ns"], 0)
        self.assertEqual(variables["CCx_Adjusted_NoWaterStress"], 0)
        self.assertEqual(variables["CCx_Adjusted"], 0)
        self.assertEqual(variables["CCxWithered"], 0)
        self.assertEqual(outputs.values["CCxWithered_sum"][5], 0)
        self.assertEqual(outputs.values["CCx_Adjusted_sum"][5], 0)

    def test_step11_builder_defaults_missing_canopy_adjustment_variables(self):
        variables = {
            "growing_season": False,
            "harvest_date": 5,
            "CC_after_harvest": 0.3,
            "CCiActual": 0.45,
            "CC_NoWaterStress": 0.5,
            "ETo": np.ones(6),
            "CCiActual_sum": np.array([0, 0, 0, 0.35, 0, 0], dtype=float),
        }
        outputs = DailyOutputs(
            values={
                "CGCadj_sum": np.zeros(6),
                "CCxWithered_sum": np.zeros(6),
                "CCx_Adjusted_sum": np.zeros(6),
            }
        )

        call = build_step11_canopy_cover_call(
            variables,
            day=6,
            state=DailyState(),
            context=DailyContext(day_num_year=6),
            outputs=outputs,
        )

        call.run()

        self.assertEqual(variables["CC_Adjusted"], 0)
        self.assertEqual(variables["CC_Adjusted_NoWaterStress"], 0)
        self.assertEqual(variables["CCx_w_ns"], 0)
        self.assertEqual(variables["CCx_Adjusted_NoWaterStress"], 0)
        self.assertEqual(variables["CCx_Adjusted"], 0)
        self.assertEqual(variables["CCxWithered"], 0)

    def test_step12_builder_updates_soil_evaporation_variables(self):
        variables = {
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
        }

        call = build_step12_soil_evaporation_call(
            variables,
            day=1,
            state=DailyState(),
            context=DailyContext(day_num_year=1),
            outputs=DailyOutputs(),
        )

        self.assertEqual(call.module_name, "step12_soil_evaporation")

        call.run()

        self.assertEqual(variables["EAct"], 1.0)
        self.assertEqual(variables["EPot"], 1.0)
        self.assertEqual(variables["surface_storage"], 1.0)
        np.testing.assert_array_equal(variables["Compartment_WaterContent"], np.array([0.25]))

    def test_step12_builder_defaults_missing_evaporation_layer_state(self):
        variables = {
            "DAP": -1,
            "ETo_today": 2.0,
            "surface_storage": 2.0,
            "Compartment_WaterContent": np.array([0.25]),
            "Irr": 0.0,
            "IrrMethod": 1,
            "Infl": 0.0,
            "CCiActual": 0.0,
            "CC_Adjusted": 0.0,
            "CCxWithered": 0.0,
            "CCx_Adjusted": 0.0,
            "EvapLimitON": False,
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
        }

        call = build_step12_soil_evaporation_call(
            variables,
            day=1,
            state=DailyState(),
            context=DailyContext(day_num_year=1),
            outputs=DailyOutputs(),
        )

        call.run()

        self.assertIn("EvapWCsurf", variables)
        self.assertIn("Wstage2", variables)
        self.assertIn("EvapZ", variables)
        self.assertIn("Evap_stage2", variables)

    def test_step13_builder_updates_transpiration_variables_when_not_growing(self):
        variables = {
            "growing_season": False,
            "Tr": 3.0,
            "TrAct": 2.5,
            "TrPot0": 4.0,
            "TrPot_NS": 3.5,
            "IrrNet": 8.0,
            "Irr_net_cum": 10.0,
            "Tr_ratio": 0.5,
            "SumWaBal_Tpot": 100.0,
            "SumWaBal_Tact": 80.0,
            "Kctrx_NS": 1.1,
            "KsCold": 0.9,
        }
        outputs = DailyOutputs(values={"TrPot0_sum": np.zeros(1)})

        call = build_step13_transpiration_call(
            variables,
            day=1,
            state=DailyState(),
            context=DailyContext(day_num_year=1),
            outputs=outputs,
        )

        self.assertEqual(call.module_name, "step13_transpiration")

        call.run()

        self.assertEqual(variables["TrAct"], 0)
        self.assertEqual(variables["TrPot0"], 0)
        self.assertEqual(variables["TrPot_NS"], 0)
        self.assertEqual(variables["IrrNet"], 0)
        self.assertEqual(variables["Irr_net_cum"], 0)
        self.assertEqual(variables["Tr_pot_irri"], 0)
        self.assertEqual(variables["Tr"], 0)
        self.assertEqual(variables["SumWaBal_Tpot"], 100.0)
        self.assertEqual(variables["SumWaBal_Tact"], 80.0)
        self.assertEqual(variables["Kctrx_NS"], 1.1)
        self.assertEqual(variables["KsCold"], 0.9)

    def test_step14_builder_updates_groundwater_inflow(self):
        variables = {
            "wt_in_soil": True,
            "z_WT": 0.12,
            "Z_profile": SoilProfile(),
            "Soil_nComp": 3,
            "Compartment_WaterContent": np.array([0.40, 0.30, 0.20]),
        }

        call = build_step14_groundwater_inflow_call(
            variables,
            day=1,
            state=DailyState(),
            context=DailyContext(day_num_year=1),
            outputs=DailyOutputs(),
        )

        self.assertEqual(call.module_name, "step14_groundwater_inflow")

        call.run()

        self.assertAlmostEqual(variables["GwIn"], 93.0)

    def test_step15_builder_updates_reference_harvest_index_when_not_growing(self):
        variables = {
            "growing_season": False,
            "DAP": 0,
            "DelayedDays": 0,
            "HIref": 0.4,
            "HI_final": 0.5,
            "CCiActual": 0.0,
            "CCxWithered": 0.0,
            "DaysToFlowering": 50,
            "CropType": 2,
            "plant_Regrowth": False,
            "HIo": 0.50,
            "HIini": 0.01,
            "tLinSwitch": 25,
            "HIGC": 0.12,
            "dHILinear": 0.004,
            "DaysYieldFormation": 40,
            "epsilon_0": 2.22e-16,
            "PercCCxHIfinal": 0.05,
        }

        call = build_step15_reference_harvest_index_call(
            variables,
            day=1,
            state=DailyState(),
            context=DailyContext(day_num_year=1),
            outputs=DailyOutputs(),
        )

        self.assertEqual(call.module_name, "step15_reference_harvest_index")

        call.run()

        self.assertEqual(variables["HIref"], 0)
        self.assertEqual(variables["HI_final"], 0.5)
        self.assertFalse(variables["YieldForm"])
        self.assertEqual(variables["PctLagPhase"], 0)

    def test_step16_builder_updates_biomass_defaults_when_not_growing(self):
        variables = {
            "growing_season": False,
            "DAP": 0,
            "DelayedDays": 0,
            "HIref": 0,
            "PctLagPhase": 0,
            "B": 100.0,
            "B_NS": 110.0,
            "CC_Adjusted_NoWaterStress": 0.0,
            "Tr": 0.0,
            "DaysToFlowering": 50,
            "CropType": 2,
            "crop_determinacy": True,
            "GDDays_YieldFormation": 300.0,
            "DaysYieldFormation": 30.0,
            "WP": 30.0,
            "WPy": 80.0,
            "ftype": 0.5,
            "fCO2": 1.2,
            "Kctrx_NS": 1.1,
            "ETo_today": 5.0,
            "KsCold": 0.9,
        }

        call = build_step16_biomass_accumulation_call(
            variables,
            day=1,
            state=DailyState(),
            context=DailyContext(day_num_year=1),
            outputs=DailyOutputs(),
        )

        self.assertEqual(call.module_name, "step16_biomass_accumulation")

        call.run()

        self.assertEqual(variables["B"], 100.0)
        self.assertEqual(variables["B_NS"], 110.0)
        self.assertEqual(variables["WPadj"], 30.0)
        self.assertEqual(variables["dB"], 0)
        self.assertEqual(variables["dB_NS"], 0)

    def test_step17_builder_updates_harvest_index_when_not_growing(self):
        variables = {
            "growing_season": False,
            "harvest_index": 0.3,
            "harvest_index_adj": 0.2,
            "Pre_Adj": False,
            "HIref": 0.25,
            "DAP": 0,
            "DelayedDays": 0,
            "YieldForm": False,
            "f_pre": 1.0,
            "f_post": 1.0,
            "f_pol": 1.0,
            "ScorAT1": 0.1,
            "ScorAT2": 0.2,
            "fpost_upp": 1.0,
            "fpost_dwn": 1.0,
            "CCiActual": 0.0,
            "B": 100.0,
            "B_NS": 110.0,
            "Compartment_WaterContent": np.array([0.25]),
            "TimeEarlySenescence": 0.0,
            "Tmin": np.array([10.0]),
            "Tmax": np.array([25.0]),
            "root_zone_WC": lambda *args: None,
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
            "water_stress": lambda *args: None,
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
        }

        call = build_step17_harvest_index_call(
            variables,
            day=1,
            state=DailyState(),
            context=DailyContext(day_num_year=1),
            outputs=DailyOutputs(),
        )

        self.assertEqual(call.module_name, "step17_harvest_index")

        call.run()

        self.assertEqual(variables["harvest_index"], 0)
        self.assertEqual(variables["harvest_index_adj"], 0)
        self.assertFalse(variables["Pre_Adj"])
        self.assertEqual(variables["f_pre"], 1.0)
        self.assertEqual(variables["f_post"], 1.0)
        self.assertEqual(variables["f_pol"], 1.0)
        self.assertEqual(variables["ScorAT1"], 0.1)
        self.assertEqual(variables["ScorAT2"], 0.2)
        self.assertEqual(variables["fpost_upp"], 1.0)
        self.assertEqual(variables["fpost_dwn"], 1.0)

    def test_finalize_builder_updates_daily_outputs(self):
        variables = {
            "growing_season": True,
            "B": 200.0,
            "harvest_index_adj": 0.5,
            "GDD_now": 1000.0,
            "crop_mature": False,
            "Zr": 0.8,
            "Compartment_WaterContent": np.array([0.30, 0.31]),
            "IrrNet": 2.0,
            "PreIrr_amount": 3.0,
            "Irr_net_cum": 10.0,
            "IrrMethod": 4,
            "Irr": 1.0,
            "Irr_cum": 4.0,
            "DAP": 30,
            "DelayedDays": 0,
            "DaysToEmergence": 5,
            "CCiActual": 0.4,
            "No_More_Crop": False,
            "Tr": 2.2,
            "EAct": 0.6,
            "CC_NoWaterStress": 0.5,
            "TimeEarlySenescence": 0.0,
            "Tr_ratio": 0.9,
            "Yield": 0.0,
            "Wr": 0.0,
            "water_root_depletion_Zt": 0.0,
            "water_root_depletion_Rz": 0.0,
            "TAW_Zt": 0.0,
            "TAW_Rz": 0.0,
            "IrrDay": 0.0,
            "IrrTot": 0.0,
            "Depletion": 0.0,
            "taw": 0.0,
            "Fert_stress_GGCMI": 0.8,
            "GDDays_ToMaturity": 900.0,
            "root_zone_WC": lambda *args: (
                12.0,
                1.0,
                2.0,
                10.0,
                20.0,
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
            ),
            "Z_profile": object(),
            "Soil_top_layer": 0.1,
            "RootMin": 0.1,
            "AnaeroPoint": 5.0,
            "roundc": round,
        }
        outputs = DailyOutputs(
            values={
                "CCiActual_sum": np.zeros(1),
                "B_sum": np.zeros(1),
                "HI_sum": np.zeros(1),
                "Yield_sum": np.zeros(1),
                "Zr_sum": np.zeros(1),
                "Tr_sum": np.zeros(1),
                "Compartment_WaterContent_sum": np.zeros((1, 2)),
                "EvaP_sum": np.zeros(1),
                "CC_NoWaterStress_sum": np.zeros(1),
                "TimeEarlySenescence_sum": np.zeros(1),
                "Tr_ratio_sum": np.zeros(1),
                "Wr_sum": np.zeros(1),
            }
        )

        call = build_finalize_day_call(
            variables,
            day=1,
            state=DailyState(),
            context=DailyContext(day_num_year=1),
            outputs=outputs,
        )

        self.assertEqual(call.module_name, "finalize_day")

        call.run()

        self.assertAlmostEqual(variables["Yield"], 0.8)
        self.assertTrue(variables["crop_mature"])
        self.assertEqual(variables["IrrNet"], 5.0)
        self.assertEqual(variables["Irr_net_cum"], 13.0)
        self.assertEqual(outputs.values["Yield_sum"][0], 0.8)

    def test_finalize_builder_defaults_outputs_computed_inside_finalize_step(self):
        variables = {
            "growing_season": False,
            "B": 0.0,
            "harvest_index_adj": 0.0,
            "GDD_now": 0.0,
            "crop_mature": False,
            "Zr": 0.0,
            "Compartment_WaterContent": np.array([0.30, 0.31]),
            "IrrNet": 0.0,
            "PreIrr_amount": 0.0,
            "Irr_net_cum": 0.0,
            "IrrMethod": 0,
            "Irr": 0.0,
            "Irr_cum": 0.0,
            "DAP": -1,
            "DelayedDays": 0,
            "DaysToEmergence": 5,
            "CCiActual": 0.0,
            "No_More_Crop": False,
            "Tr": 0.0,
            "EAct": 0.0,
            "CC_NoWaterStress": 0.0,
            "TimeEarlySenescence": 0.0,
            "Tr_ratio": 1.0,
            "Yield": 0.0,
            "Fert_stress_GGCMI": 1.0,
            "GDDays_ToMaturity": 900.0,
            "root_zone_WC": lambda *args: (
                12.0,
                1.0,
                2.0,
                10.0,
                20.0,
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
            ),
            "Z_profile": object(),
            "Soil_top_layer": 0.1,
            "RootMin": 0.1,
            "AnaeroPoint": 5.0,
            "roundc": round,
        }
        outputs = DailyOutputs(
            values={
                "CCiActual_sum": np.zeros(1),
                "B_sum": np.zeros(1),
                "HI_sum": np.zeros(1),
                "Yield_sum": np.zeros(1),
                "Zr_sum": np.zeros(1),
                "Tr_sum": np.zeros(1),
                "Compartment_WaterContent_sum": np.zeros((1, 2)),
                "EvaP_sum": np.zeros(1),
                "CC_NoWaterStress_sum": np.zeros(1),
                "TimeEarlySenescence_sum": np.zeros(1),
                "Tr_ratio_sum": np.zeros(1),
                "Wr_sum": np.zeros(1),
            }
        )

        call = build_finalize_day_call(
            variables,
            day=1,
            state=DailyState(),
            context=DailyContext(day_num_year=1),
            outputs=outputs,
        )

        call.run()

        self.assertEqual(variables["Wr"], 12.0)
        self.assertEqual(variables["IrrDay"], 0)
        self.assertEqual(variables["IrrTot"], 0)


if __name__ == "__main__":
    unittest.main()
