"""Standalone AquaCrop simulation entry point.

This module contains the simulation runner used by the package. It does not
import calibration libraries and does not read input paths at import time.
"""

import numpy as np

import aquacrop_pipeline.aquacrop_math as aquacrop_math
from aquacrop_pipeline.inputs import get_year_co2
from aquacrop_pipeline.inputs import load_co2_table
from aquacrop_pipeline.inputs import load_location_climate_arrays
from aquacrop_pipeline.daily.context import DailyContext
from aquacrop_pipeline.daily.outputs import DailyOutputs
from aquacrop_pipeline.daily.state import DailyState
from aquacrop_pipeline.daily import get_default_daily_bridge_builders
from aquacrop_pipeline.daily import make_daily_step_calls
from aquacrop_pipeline.daily import run_daily_step_sequence
from aquacrop_pipeline.model_setup import determine_water_table_presence
from aquacrop_pipeline.model_setup import prepare_run_options
from aquacrop_pipeline.model_setup import prepare_simulation_crop_parameters
from aquacrop_pipeline.model_setup import prepare_soil_profile
from aquacrop_pipeline.model_setup import prepare_static_model_parameters
from aquacrop_pipeline.yearly import initialize_year_output_arrays
from aquacrop_pipeline.yearly import initialize_year_state_values
from aquacrop_pipeline.yearly import prepare_year_calendar_parameters
from aquacrop_pipeline.yearly import prepare_year_climate_inputs
from aquacrop_pipeline.yearly import prepare_year_growth_parameters

def run_aquacrop_simulation(
    location_index=None,
    irrigation_method=None,
    start_year=None,
    end_year=None,
    planting_date=None,
    harvest_date=None,
    sand_perc=None,
    clay_perc=None,
    silt_perc=None,
    soil_depth_bounds=None,
    Fert_rate=None,
    Fert_or_not=True,
    *,
    input_config=None,
    input_paths=None,
    crop_para=None,
    parameter_mode="default",
    customized_parameters=None,
    climate_start_year=None,
    co2_file_name=None,
    sol_cache=None,
    co2_table=None,
    debug=False,
):
    if sol_cache is None:
        sol_cache = {}

    if location_index is None:
        raise ValueError("location_index is required")
    if input_config is not None:
        if input_paths is None and hasattr(input_config, "INPUT_PATHS"):
            input_paths = input_config.INPUT_PATHS
        if parameter_mode == "default" and hasattr(input_config, "PARAMETER_MODE"):
            parameter_mode = input_config.PARAMETER_MODE
        if customized_parameters is None and hasattr(input_config, "CUSTOMIZED_PARAMETERS"):
            customized_parameters = input_config.CUSTOMIZED_PARAMETERS
        if climate_start_year is None and hasattr(input_config, "CLIMATE_START_YEAR"):
            climate_start_year = input_config.CLIMATE_START_YEAR
        if co2_file_name is None and hasattr(input_config, "CO2_FILE_NAME"):
            co2_file_name = input_config.CO2_FILE_NAME
    if input_paths is None:
        raise ValueError("input_paths is required")
    if crop_para is None:
        raise ValueError("crop_para is required")
    if climate_start_year is None:
        raise ValueError(
            "climate_start_year is required. Set CLIMATE_START_YEAR in the input config "
            "or pass climate_start_year directly to run_aquacrop_simulation()."
        )
    climate_start_year = int(climate_start_year)
    if co2_table is None and co2_file_name is None:
        co2_file_name = "RCP4-5.CO2"
    if parameter_mode == "default":
        customized_parameters = None
    elif parameter_mode != "customized":
        raise ValueError("parameter_mode must be 'default' or 'customized'")

    if irrigation_method is None:
        irrigation_method = 0

    run_options = prepare_run_options(
        irrigation_method=irrigation_method,
        Fert_rate=Fert_rate,
        Fert_or_not=Fert_or_not,
    )
    Fert_stress_GGCMI = run_options["Fert_stress_GGCMI"]
    IrrMethod = run_options["IrrMethod"]

    crop_parameters = prepare_simulation_crop_parameters(crop_para, customized_parameters)
    GDDays_ToSenescence = crop_parameters["GDDays_ToSenescence"]
    GDDays_ToMaturity = crop_parameters["GDDays_ToMaturity"]
    GDDays_ToFlowering = crop_parameters["GDDays_ToFlowering"]
    GDDays_YieldFormation = crop_parameters["GDDays_YieldFormation"]
    Tbase = crop_parameters["Tbase"]
    PlantingDens = crop_parameters["PlantingDens"]
    CCx = crop_parameters["CCx"]
    CGC = crop_parameters["CGC"]
    CDC = crop_parameters["CDC"]
    RootMax = crop_parameters["RootMax"]
    SmaxBotQuarter = crop_parameters["SmaxBotQuarter"]
    KcTop = crop_parameters["KcTop"]
    WP = crop_parameters["WP"]
    WPy = crop_parameters["WPy"]
    HIo = crop_parameters["HIo"]
    GDtranspLow = crop_parameters["GDtranspLow"]
    P_up_Senescence = crop_parameters["P_up_Senescence"]
    CropTheat = crop_parameters["CropTheat"]
    PollinationTempRange = crop_parameters["PollinationTempRange"]
    GDDays_ToEmergence = crop_parameters["GDDays_ToEmergence"]
    GDDLengthFlowering = crop_parameters["GDDLengthFlowering"]
    Tupper = crop_parameters["Tupper"]
    CropTcold = crop_parameters["CropTcold"]
    P_low_Expansion = crop_parameters["P_low_Expansion"]
    P_up_Expansion_delta = crop_parameters["P_up_Expansion_delta"]
    P_up_Expansion = crop_parameters["P_up_Expansion"]
    KsShapeFactor_Expansion = crop_parameters["KsShapeFactor_Expansion"]
    P_up_stomata = crop_parameters["P_up_stomata"]
    KsShapeFactor_Stomata = crop_parameters["KsShapeFactor_Stomata"]
    KsShapeFactor_Senescence = crop_parameters["KsShapeFactor_Senescence"]
    P_up_Pollination = crop_parameters["P_up_Pollination"]
    CCEffectEvapLate = crop_parameters["CCEffectEvapLate"]
    GDDays_ToMaxRooting = crop_parameters["GDDays_ToMaxRooting"]

    days_since_1901 = aquacrop_math.days_since_1901
    roundc_int32 = aquacrop_math.roundc_int32
    roundc = aquacrop_math.roundc
    water_stress = aquacrop_math.water_stress
    Gravel_mass_to_vol = aquacrop_math.Gravel_mass_to_vol
    root_zone_WC = aquacrop_math.root_zone_WC
    growth_stage = aquacrop_math.growth_stage
    CC_development_growth = aquacrop_math.CC_development_growth
    CC_development_decline = aquacrop_math.CC_development_decline
    cc_required_time = aquacrop_math.cc_required_time
    adjust_CCx = aquacrop_math.adjust_CCx
    update_CCx_CDC = aquacrop_math.update_CCx_CDC
    LengthCanopyDecline = aquacrop_math.LengthCanopyDecline
    Evap_layer_WC = aquacrop_math.Evap_layer_WC
    SoilEvaporationReductionCoefficient = aquacrop_math.SoilEvaporationReductionCoefficient
    Calculate_KsCold = aquacrop_math.Calculate_KsCold
    aeration_stress = aquacrop_math.aeration_stress
    calculate_DAP = aquacrop_math.calculate_DAP
    first_day_exceed_threshold = aquacrop_math.first_day_exceed_threshold
    temperature_stress = aquacrop_math.temperature_stress
    BMRange = aquacrop_math.BMRange
    HIadj_pre_anthe = aquacrop_math.HIadj_pre_anthe
    HIadj_pol = aquacrop_math.HIadj_pol
    HIadj_post_anthe = aquacrop_math.HIadj_post_anthe

    epsilon_0 = 2.22e-16

    location_climate = load_location_climate_arrays(input_paths, location_index)
    Tmin_sum = location_climate.tmin
    Tmax_sum = location_climate.tmax
    Precp_sum = location_climate.precp
    ETo_sum = location_climate.ETo
    static_parameters = prepare_static_model_parameters(
        crop_para=crop_para,
        plant_pop=PlantingDens,
        GDDays_ToEmergence=GDDays_ToEmergence,
        P_up_Expansion=P_up_Expansion,
        P_up_stomata=P_up_stomata,
        P_up_Senescence=P_up_Senescence,
        P_up_Pollination=P_up_Pollination,
        P_low_Expansion=P_low_Expansion,
        KsShapeFactor_Expansion=KsShapeFactor_Expansion,
        KsShapeFactor_Stomata=KsShapeFactor_Stomata,
        KsShapeFactor_Senescence=KsShapeFactor_Senescence,
    )
    GDDMethod = static_parameters["GDDMethod"]
    CropType = static_parameters["CropType"]
    Irr_net_cum = static_parameters["Irr_net_cum"]
    FieldMngt_Mulch = static_parameters["FieldMngt_Mulch"]
    f_Mulch = static_parameters["f_Mulch"]
    Pct_Mulch = static_parameters["Pct_Mulch"]
    Wet_surf = static_parameters["Wet_surf"]
    MaxIrrSeason = static_parameters["MaxIrrSeason"]
    Irr_cum = static_parameters["Irr_cum"]
    Irr_efficiency = static_parameters["Irr_efficiency"]
    NetIrrSMT = static_parameters["NetIrrSMT"]
    Irr_Schedule = static_parameters["Irr_Schedule"]
    MaxIrr = static_parameters["MaxIrr"]
    Protected_Seed = static_parameters["Protected_Seed"]
    Seedling = static_parameters["Seedling"]
    Soil_AdjCN = static_parameters["Soil_AdjCN"]
    Soil_zCN = static_parameters["Soil_zCN"]
    GravelMass_percent = static_parameters["GravelMass_percent"]
    water_table = static_parameters["water_table"]
    z_WT = static_parameters["z_WT"]
    dz_num = static_parameters["dz_num"]
    with_beta = static_parameters["with_beta"]
    beta = static_parameters["beta"]
    f_ETadj = static_parameters["f_ETadj"]
    plant_Regrowth = static_parameters["plant_Regrowth"]
    CC_after_harvest = static_parameters["CC_after_harvest"]
    P_low_stomata = static_parameters["P_low_stomata"]
    P_low_Senescence = static_parameters["P_low_Senescence"]
    P_low_Pollination = static_parameters["P_low_Pollination"]
    crop_p_up = static_parameters["crop_p_up"]
    crop_p_lo = static_parameters["crop_p_lo"]
    KsShapeFactor_Pollination = static_parameters["KsShapeFactor_Pollination"]
    fshape_w = static_parameters["fshape_w"]
    AnaeroPoint = static_parameters["AnaeroPoint"]
    TimeEarlySenescence = static_parameters["TimeEarlySenescence"]
    CCx_early_sen = static_parameters["CCx_early_sen"]
    Zr = static_parameters["Zr"]
    CCiActual = static_parameters["CCiActual"]
    CC_NoWaterStress = static_parameters["CC_NoWaterStress"]
    CCx_Adjusted = static_parameters["CCx_Adjusted"]
    CCxWithered = static_parameters["CCxWithered"]
    CCx_w_ns = static_parameters["CCx_w_ns"]
    Tr_ratio = static_parameters["Tr_ratio"]
    RootShape = static_parameters["RootShape"]
    fshape_root_ws = static_parameters["fshape_root_ws"]
    half_GDDays_ToEmergence = static_parameters["half_GDDays_ToEmergence"]
    RootMin = static_parameters["RootMin"]
    Pct_z_starting = static_parameters["Pct_z_starting"]
    Tr_pot = static_parameters["Tr_pot"]
    EPot = static_parameters["EPot"]
    SizeSeeding = static_parameters["SizeSeeding"]
    CCo = static_parameters["CCo"]
    CD_CGC = static_parameters["CD_CGC"]
    Adjust_soil_CN = static_parameters["Adjust_soil_CN"]
    Management_CNcorrection = static_parameters["Management_CNcorrection"]
    CN_adj_YorN = static_parameters["CN_adj_YorN"]
    FieldMngt_SRinhb = static_parameters["FieldMngt_SRinhb"]
    FieldMngt_Bunds = static_parameters["FieldMngt_Bunds"]
    Management_BundHeight = static_parameters["Management_BundHeight"]
    FieldMngt_BundWater = static_parameters["FieldMngt_BundWater"]
    surface_storage = static_parameters["surface_storage"]
    CR_power_x = static_parameters["CR_power_x"]
    WC_Germ_Thr = static_parameters["WC_Germ_Thr"]
    KcDecline = static_parameters["KcDecline"]
    crop_determinacy = static_parameters["crop_determinacy"]
    soil_profile = prepare_soil_profile(
        sand_perc=sand_perc,
        clay_perc=clay_perc,
        silt_perc=silt_perc,
        soil_depth_bounds=soil_depth_bounds,
        RootMax=RootMax,
        SmaxBotQuarter=SmaxBotQuarter,
        crop_para=crop_para,
        input_paths=input_paths,
        sol_cache=sol_cache,
        dz_num=dz_num,
    )
    Z_profile = soil_profile["Z_profile"]
    Compartment_WaterContent = soil_profile["Compartment_WaterContent"]
    REW = soil_profile["REW"]
    CN = soil_profile["CN"]
    Soil_top_layer = soil_profile["Soil_top_layer"]
    Soil_nLayer = soil_profile["Soil_nLayer"]
    Soil_nComp = soil_profile["Soil_nComp"]
    SxTop = soil_profile["SxTop"]
    SxBot = soil_profile["SxBot"]
    Soil_CRa = soil_profile["Soil_CRa"]
    Soil_CRb = soil_profile["Soil_CRb"]
    wt_in_soil = determine_water_table_presence(
        water_table=water_table,
        z_profile=Z_profile,
        z_wt=z_WT,
    )
    Yearly_Yield_sum = np.zeros((end_year-start_year+1))
    for year in range(start_year ,end_year+1):
        if debug:
            print(year)
        year_climate = prepare_year_climate_inputs(
            year=year,
            planting_date=planting_date,
            tmin_sum=Tmin_sum,
            tmax_sum=Tmax_sum,
            precp_sum=Precp_sum,
            ETo_sum=ETo_sum,
            GDDMethod=GDDMethod,
            Tupper=Tupper,
            Tbase=Tbase,
            climate_start_year=climate_start_year,
        )
        day_num_year = year_climate["day_num_year"]
        Tmin = year_climate["Tmin"]
        Tmax = year_climate["Tmax"]
        Precp = year_climate["Precp"]
        ETo = year_climate["ETo"]
        T_mean = year_climate["T_mean"]
        GDD_daily = year_climate["GDD_daily"]
        GDD = year_climate["GDD"]
        year_state = initialize_year_state_values(CCo=CCo, CCx=CCx)
        S_cor = year_state["S_cor"]
        ## Set
        germination = year_state["germination"]
        crop_dead = year_state["crop_dead"]
        crop_mature = year_state["crop_mature"]
        No_More_Crop = year_state["No_More_Crop"]
        year_calendar = prepare_year_calendar_parameters(
            GDD=GDD,
            GDDays_ToEmergence=GDDays_ToEmergence,
            GDDays_ToSenescence=GDDays_ToSenescence,
            GDDays_ToMaturity=GDDays_ToMaturity,
            GDDays_ToFlowering=GDDays_ToFlowering,
            GDDLengthFlowering=GDDLengthFlowering,
            GDDays_YieldFormation=GDDays_YieldFormation,
            crop_determinacy=crop_para[56],
            CropType=CropType,
            DaysYieldFormation_default=crop_para[58],
            CCo=CCo,
            CCx=CCx,
            CGC=CGC,
            first_day_exceed_threshold=first_day_exceed_threshold,
        )
        gdd_len = year_calendar["gdd_len"]
        cd_sentinel = year_calendar["cd_sentinel"]
        DaysToEmergence = year_calendar["DaysToEmergence"]
        DaysToSenescence = year_calendar["DaysToSenescence"]
        
        ##6
        Tr_pot_irri = year_state["Tr_pot_irri"]
        
        
        ## 11
        Delayed_GDDays = year_state["Delayed_GDDays"]
        DelayedDays = year_state["DelayedDays"]
        CCxWithered = year_state["CCxWithered"]
        SumEToStress = year_state["SumEToStress"]
        SumWaBal_Tpot = year_state["SumWaBal_Tpot"]
        SumWaBal_Tact = year_state["SumWaBal_Tact"]
        CC_dormant = year_state["CC_dormant"]
        SumEToDelaySenescence = year_state["SumEToDelaySenescence"] 
        DayLastCut = year_state["DayLastCut"]
        CCo_Adjusted = year_state["CCo_Adjusted"]
        TimeEarlySenescence = year_state["TimeEarlySenescence"] ## inital setting
        EvapLimitON = year_state["EvapLimitON"] ## inital premature sens
        GDD_Canopy10pct = year_calendar["GDD_Canopy10pct"]
        GDDays_ToMaxCanopy = year_calendar["GDDays_ToMaxCanopy"]
        DaysToMaxCanopy = year_calendar["DaysToMaxCanopy"]
        DaysToMaturity = year_calendar["DaysToMaturity"]
        DaysToFlowering = year_calendar["DaysToFlowering"]
        GDDays_FinalCCx = year_calendar["GDDays_FinalCCx"]
        DaysFinalCCx = year_calendar["DaysFinalCCx"]
        GDDays_ToHIo = year_calendar["GDDays_ToHIo"]
        DaysToHIo = year_calendar["DaysToHIo"]
        DaysYieldFormation = year_calendar["DaysYieldFormation"]
        GDDays_ToFloweringEnd = year_calendar["GDDays_ToFloweringEnd"]
        DaysToFloweringEnd = year_calendar["DaysToFloweringEnd"]
        DaysLengthFlowering = year_calendar["DaysLengthFlowering"]
            
        
        ## 12
        EvapZmin = year_state["EvapZmin"]
        EvapZmax = year_state["EvapZmax"]
        Kex = year_state["Kex"] ## evaporation coefficient  default 1.1, can be changed
        # CCEffectEvapLate: set once from crop_para[40] before the year loop (non-calibrated)
        
        Evap_time_steps = year_state["Evap_time_steps"] ## based on manual
        Wrel_evapZ_expand = year_state["Wrel_evapZ_expand"] ## when Wrel drops below a threshold (set at Wrel = 0.4), Ze,top expands to a maximum depth which is a program parameter. Its default value is 0.3 m and the range is 0.15 to 0.50 m
        f_k_evp = year_state["f_k_evp"]  ## decline shape factor, default at four but can be changed pg100
        
        ## 13
        day_submerged = year_state["day_submerged"]
        aer_days = year_state["aer_days"]
        age_days = year_state["age_days"]
        age_days_ns = year_state["age_days_ns"]
        if co2_table is None:
            co2_table = load_co2_table(input_paths, co2_file_name=co2_file_name)
        CO2i = get_year_co2(co2_table, year, co2_file_name=co2_file_name or "CO2 table")
        f_a_Tr = year_state["f_a_Tr"] ## default at 1, can vary between 0.1 and 4
        TrColdStress = year_state["TrColdStress"] ## T or F for cold stress on Tr
        # GDtranspLow supplied by calibration vector
        GDD_lo = year_state["GDD_lo"]
        Days_aer_lag = year_state["Days_aer_lag"] # number of days lag before aeration affect crop
        aer_days_comp = np.zeros(len(Z_profile.dz))
        
        ##15
        year_growth = prepare_year_growth_parameters(
            DaysYieldFormation=DaysYieldFormation,
            HIo=HIo,
            WP=WP,
            WPy=WPy,
            CO2i=CO2i,
            crop_para=crop_para,
        )
        CO2Ref = year_growth["CO2Ref"]
        PercCCxHIfinal = year_growth["PercCCxHIfinal"]
        HI_final = year_growth["HI_final"]
        HIini = year_growth["HIini"]
        HIref = year_growth["HIref"]
        HIGC = year_growth["HIGC"]
        tLinSwitch = year_growth["tLinSwitch"]
        dHILinear = year_growth["dHILinear"]
        ##16 
        B = year_state["B"]
        B_NS = year_state["B_NS"]
        fsink = year_growth["fsink"]
        bSted = year_growth["bSted"]
        bFace = year_growth["bFace"]
        ftype = year_growth["ftype"]
        fCO2 = year_growth["fCO2"]
        
        
        ## 17
        Yield = year_state["Yield"]
        harvest_index = year_state["harvest_index"]
        harvest_index_adj = year_state["harvest_index_adj"]
        #PollinationTempRange = 5
        Pre_Adj = year_state["Pre_Adj"]
        f_post = year_state["f_post"]
        f_pre = year_state["f_pre"]
        ScorAT1 = year_state["ScorAT1"]
        ScorAT2 = year_state["ScorAT2"]
        fpost_upp = year_state["fpost_upp"]
        fpost_dwn = year_state["fpost_dwn"]
        
        dHI_anthe = year_growth["dHI_anthe"]
        fExcess = year_growth["fExcess"]
        f_pol = year_growth["f_pol"]
        HI_aCoeff = year_growth["HI_aCoeff"] # Coefficient describing positive impact on HI of restricted vegetative growth during yield formation
        HI_bCoeff = year_growth["HI_bCoeff"] #  Coefficient describing negative impact on HI of stomatal closure during yield formation
        DHImax = year_growth["DHImax"]
        

        year_outputs = initialize_year_output_arrays(day_num_year=day_num_year, soil_compartments=12)
        CCiActual_sum = year_outputs["CCiActual_sum"]
        CC_NoWaterStress_sum = year_outputs["CC_NoWaterStress_sum"]
        B_sum = year_outputs["B_sum"]
        HI_sum = year_outputs["HI_sum"]
        Yield_sum = year_outputs["Yield_sum"]
        Zr_sum = year_outputs["Zr_sum"]
        Tr_sum = year_outputs["Tr_sum"]
        Compartment_WaterContent_sum = year_outputs["Compartment_WaterContent_sum"]
        EvaP_sum = year_outputs["EvaP_sum"]
        TimeEarlySenescence_sum = year_outputs["TimeEarlySenescence_sum"]
        Tr_ratio_sum = year_outputs["Tr_ratio_sum"]
        Kctrx_sum = year_outputs["Kctrx_sum"]
        Wr_sum = year_outputs["Wr_sum"]
        CCxSFCD_sum = year_outputs["CCxSFCD_sum"]
        WS_sen_sum = year_outputs["WS_sen_sum"]
        day_tmp_sum = year_outputs["day_tmp_sum"]
        B_NS_sum = year_outputs["B_NS_sum"]
        f_pre_sum = year_outputs["f_pre_sum"]
        HImult_sum = year_outputs["HImult_sum"]
        CGCadj_sum = year_outputs["CGCadj_sum"]
        TrPot0_sum = year_outputs["TrPot0_sum"]
        Fluxout_sum = year_outputs["Fluxout_sum"]
        CCxWithered_sum = year_outputs["CCxWithered_sum"]
        CCx_Adjusted_sum = year_outputs["CCx_Adjusted_sum"]
        DelayedDays_sum = year_outputs["DelayedDays_sum"]
        DayLastCut_sum = year_outputs["DayLastCut_sum"]
        #===========================================================================================================================================================================================
        for day in range(1, day_num_year+1): 
            if crop_mature == False and crop_dead == False and day >= planting_date and day <= harvest_date:
                growing_season = True
            else:
                growing_season = False
            DAP = day - planting_date ## to make consistency with AquaCrop OSPY and FAO-AquaCrop
            if SumEToStress >= 0.1: 
                DayLastCut = days_since_1901(year,day)
            DayLastCut_sum[day-1]=DayLastCut
            ETo_today = ETo[day-1]
            daily_variables = locals().copy()
            daily_outputs = DailyOutputs(values={
                "Fluxout_sum": Fluxout_sum,
                "DelayedDays_sum": DelayedDays_sum,
                "CGCadj_sum": CGCadj_sum,
                "CCxWithered_sum": CCxWithered_sum,
                "CCx_Adjusted_sum": CCx_Adjusted_sum,
                "TrPot0_sum": TrPot0_sum,
                "CCiActual_sum": CCiActual_sum,
                "B_sum": B_sum,
                "HI_sum": HI_sum,
                "Yield_sum": Yield_sum,
                "Zr_sum": Zr_sum,
                "Tr_sum": Tr_sum,
                "Compartment_WaterContent_sum": Compartment_WaterContent_sum,
                "EvaP_sum": EvaP_sum,
                "CC_NoWaterStress_sum": CC_NoWaterStress_sum,
                "TimeEarlySenescence_sum": TimeEarlySenescence_sum,
                "Tr_ratio_sum": Tr_ratio_sum,
                "Wr_sum": Wr_sum,
            })
            daily_state = DailyState(day=day, values=daily_variables)
            daily_context = DailyContext(day_num_year=day_num_year)
            daily_bridge_builders = get_default_daily_bridge_builders(daily_variables)
            daily_step_calls = make_daily_step_calls(
                daily_bridge_builders,
                day=day,
                state=daily_state,
                context=daily_context,
                outputs=daily_outputs,
            )
            run_daily_step_sequence(daily_step_calls)

            Compartment_WaterContent = daily_variables["Compartment_WaterContent"]
            th_FC_adj = daily_variables["th_FC_adj"]
            GDD_now = daily_variables.get("GDD_now", GDD_now if "GDD_now" in locals() else 0)
            Zr = daily_variables["Zr"]
            S_cor = daily_variables.get("S_cor", S_cor if "S_cor" in locals() else 1)
            PreIrr_amount = daily_variables["PreIrr_amount"]
            PreIrr = daily_variables.get("PreIrr", PreIrr if "PreIrr" in locals() else False)
            DeepPerc = daily_variables["DeepPerc"]
            FluxOut = daily_variables["FluxOut"]
            tau = daily_variables["tau"]
            Runoff = daily_variables["Runoff"]
            Infl = daily_variables["Infl"]
            DaysSubmerged = daily_variables.get("DaysSubmerged", DaysSubmerged if "DaysSubmerged" in locals() else 0)
            Irr = daily_variables["Irr"]
            Irr_cum = daily_variables["Irr_cum"]
            Depletion = daily_variables["Depletion"]
            TAW = daily_variables.get("TAW", TAW if "TAW" in locals() else 0)
            GrowthStage = daily_variables.get("GrowthStage", GrowthStage if "GrowthStage" in locals() else 0)
            surface_storage = daily_variables["surface_storage"]
            CrTot = daily_variables["CrTot"]
            germination = daily_variables["germination"]
            Delayed_GDDays = daily_variables["Delayed_GDDays"]
            DelayedDays = daily_variables["DelayedDays"]
            Protected_Seed = daily_variables["Protected_Seed"]
            CCiActual = daily_variables["CCiActual"]
            CC_Adjusted = daily_variables["CC_Adjusted"]
            CC_NoWaterStress = daily_variables["CC_NoWaterStress"]
            CC_Adjusted_NoWaterStress = daily_variables["CC_Adjusted_NoWaterStress"]
            CCx_w_ns = daily_variables["CCx_w_ns"]
            CCx_Adjusted_NoWaterStress = daily_variables["CCx_Adjusted_NoWaterStress"]
            CCx_Adjusted = daily_variables["CCx_Adjusted"]
            CCxWithered = daily_variables["CCxWithered"]
            CCo_Adjusted = daily_variables.get("CCo_Adjusted", CCo_Adjusted if "CCo_Adjusted" in locals() else 0)
            TimeEarlySenescence = daily_variables["TimeEarlySenescence"]
            crop_dead = daily_variables["crop_dead"]
            CCx_early_sen = daily_variables.get("CCx_early_sen", CCx_early_sen if "CCx_early_sen" in locals() else 0)
            EvapLimitON = daily_variables["EvapLimitON"]
            SumEToStress = daily_variables["SumEToStress"]
            with_beta = daily_variables.get("with_beta", with_beta if "with_beta" in locals() else False)
            CCiPrev = daily_variables.get("CCiPrev", CCiActual)
            EAct = daily_variables["EAct"]
            EPot = daily_variables["EPot"]
            EvapWCsurf = daily_variables["EvapWCsurf"]
            Wstage2 = daily_variables["Wstage2"]
            EvapZ = daily_variables["EvapZ"]
            Evap_stage2 = daily_variables["Evap_stage2"]
            TrAct = daily_variables["TrAct"]
            TrPot0 = daily_variables["TrPot0"]
            TrPot_NS = daily_variables["TrPot_NS"]
            IrrNet = daily_variables["IrrNet"]
            Irr_net_cum = daily_variables["Irr_net_cum"]
            Tr_pot_irri = daily_variables["Tr_pot_irri"]
            Tr = daily_variables["Tr"]
            Tr_ratio = daily_variables["Tr_ratio"]
            SumWaBal_Tpot = daily_variables["SumWaBal_Tpot"]
            SumWaBal_Tact = daily_variables["SumWaBal_Tact"]
            Kctrx_NS = daily_variables["Kctrx_NS"]
            KsCold = daily_variables["KsCold"]
            day_submerged = daily_variables["day_submerged"]
            aer_days_comp = daily_variables["aer_days_comp"]
            aer_days = daily_variables["aer_days"]
            age_days_ns = daily_variables.get("age_days_ns", age_days_ns if "age_days_ns" in locals() else 0)
            GwIn = daily_variables["GwIn"]
            HIref = daily_variables["HIref"]
            HI_final = daily_variables["HI_final"]
            YieldForm = daily_variables["YieldForm"]
            PctLagPhase = daily_variables["PctLagPhase"]
            B = daily_variables["B"]
            B_NS = daily_variables["B_NS"]
            WPadj = daily_variables.get("WPadj", WPadj if "WPadj" in locals() else WP)
            dB = daily_variables.get("dB", dB if "dB" in locals() else 0)
            dB_NS = daily_variables.get("dB_NS", dB_NS if "dB_NS" in locals() else 0)
            harvest_index = daily_variables["harvest_index"]
            harvest_index_adj = daily_variables["harvest_index_adj"]
            Pre_Adj = daily_variables["Pre_Adj"]
            f_pre = daily_variables["f_pre"]
            f_post = daily_variables["f_post"]
            f_pol = daily_variables["f_pol"]
            ScorAT1 = daily_variables["ScorAT1"]
            ScorAT2 = daily_variables["ScorAT2"]
            fpost_upp = daily_variables["fpost_upp"]
            fpost_dwn = daily_variables["fpost_dwn"]
            Yield = daily_variables["Yield"]
            crop_mature = daily_variables["crop_mature"]
            Wr = daily_variables["Wr"]
            water_root_depletion_Zt = daily_variables["water_root_depletion_Zt"]
            water_root_depletion_Rz = daily_variables["water_root_depletion_Rz"]
            TAW_Zt = daily_variables["TAW_Zt"]
            TAW_Rz = daily_variables["TAW_Rz"]
            IrrDay = daily_variables["IrrDay"]
            IrrTot = daily_variables["IrrTot"]
            taw = daily_variables["taw"]
            No_More_Crop = daily_variables["No_More_Crop"]
            continue
        try:
            Yearly_Yield_sum[year-start_year] =Yield_sum[np.where(Yield_sum!=0)[0][-1]]
        except IndexError:
            Yearly_Yield_sum[year-start_year] = 0
    return(Yearly_Yield_sum)
