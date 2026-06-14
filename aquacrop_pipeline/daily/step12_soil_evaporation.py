"""Daily Step 12: soil evaporation."""

import numpy as np

STEP_NUMBER = 12
STEP_NAME = "Soil evaporation"
UPDATED_STATE = ("EAct", "Compartment_WaterContent", "evaporation-layer state")


def run(state, context, outputs=None):
    """Run Daily Step 12."""
    values = state.values
    params = context.values

    day = values.get("day", params.get("day"))
    DAP = values["DAP"]
    ETo_today = values["ETo_today"]
    Compartment_WaterContent = values["Compartment_WaterContent"]
    surface_storage = values["surface_storage"]
    EvapWCsurf = values["EvapWCsurf"]
    Wstage2 = values["Wstage2"]
    EvapZ = values["EvapZ"]
    Evap_stage2 = values["Evap_stage2"]
    Irr = values["Irr"]
    IrrMethod = values["IrrMethod"]
    Infl = values["Infl"]
    CCiActual = values["CCiActual"]
    CC_Adjusted = values["CC_Adjusted"]
    CCxWithered = values["CCxWithered"]
    CCx_Adjusted = values["CCx_Adjusted"]
    EvapLimitON = values["EvapLimitON"]

    Precp = params["Precp"]
    Kex = params["Kex"]
    FieldMngt_Mulch = params["FieldMngt_Mulch"]
    f_Mulch = params["f_Mulch"]
    Pct_Mulch = params["Pct_Mulch"]
    Wet_surf = params["Wet_surf"]
    REW = params["REW"]
    EvapZmin = params["EvapZmin"]
    EvapZmax = params["EvapZmax"]
    Evap_time_steps = params["Evap_time_steps"]
    Wrel_evapZ_expand = params["Wrel_evapZ_expand"]
    f_k_evp = params["f_k_evp"]
    GDD = params["GDD"]
    GDD_daily = params["GDD_daily"]
    DelayedDays = params["DelayedDays"]
    DaysToEmergence = params["DaysToEmergence"]
    DaysToMaturity = params["DaysToMaturity"]
    DaysToSenescence = params["DaysToSenescence"]
    CCEffectEvapLate = params["CCEffectEvapLate"]
    calculate_DAP = params["calculate_DAP"]
    Evap_layer_WC = params["Evap_layer_WC"]
    Z_profile = params["Z_profile"]

    if day == 1:
        EvapWCsurf = 0
        EvapZ = EvapZmin
        Evap_stage2 = True
        Wevap_SAT, Wevap_FC, Wevap_WP, Wevap_Dry, Wevap_Act = Evap_layer_WC(Compartment_WaterContent, EvapZ, Z_profile)
        Wstage2 = round((Wevap_Act - (Wevap_FC - REW)) / (Wevap_SAT - (Wevap_FC - REW)), 2)
        if Wstage2 < 0:
            Wstage2 = 0

    Precp_today = Precp[day - 1]
    if Precp_today > 0 or ((Irr > 0) and IrrMethod != 4):
        if Infl > 0:
            EvapWCsurf = Infl
            if EvapWCsurf > REW:
                EvapWCsurf = REW
            Wstage2 = 0
            EvapZ = EvapZmin
            Evap_stage2 = False

    if DAP < 0:
        EPot = Kex * ETo_today
    else:
        day_tmp_Evap = calculate_DAP(DAP, GDD[DAP], GDD_daily, GDD, DelayedDays)
        if (day_tmp_Evap < DaysToEmergence and round(CCiActual * 100) == 0) or day_tmp_Evap > DaysToMaturity:
            EPot = Kex * ETo_today
        else:
            tAdj = day_tmp_Evap
            EPotMax = Kex * ETo_today * (1 - CCxWithered * CCEffectEvapLate / 100)
            EPot = Kex * (1 - CC_Adjusted) * ETo_today
            if tAdj > DaysToSenescence and CCx_Adjusted > 0:
                if CCiActual > (CCx_Adjusted / 2):
                    if CCiActual > CCx_Adjusted:
                        mult = 0
                    else:
                        mult = (CCx_Adjusted - CCiActual) / (CCx_Adjusted / 2)
                else:
                    mult = 1
                EPot = EPot * (1 - CCx_Adjusted * (CCEffectEvapLate / 100) * mult)
                CCx_Adjusted_adj_tmp = ((1.72 * CCx_Adjusted) - (CCx_Adjusted ** 2) + 0.3 * (CCx_Adjusted ** 3))
                EPotMin = Kex * (1 - CCx_Adjusted_adj_tmp) * ETo_today
                if EPotMin < 0:
                    EPotMin = 0
                if EPot < EPotMin:
                    EPot = EPotMin
                elif EPot > EPotMax:
                    EPot = EPotMax
            if EvapLimitON == True:
                if EPot > EPotMax:
                    EPot = EPotMax

    if surface_storage < 0.000001:
        if FieldMngt_Mulch == False:
            EPotMul = EPot
        elif FieldMngt_Mulch == True:
            EPotMul = EPot * (1 - f_Mulch * (Pct_Mulch / 100))
    else:
        EPotMul = EPot

    if Irr > 0 and IrrMethod != 4:
        if Precp_today > 1 or surface_storage > 0:
            EPotIrr = EPot
        else:
            EPotIrr = EPot * (Wet_surf / 100)
    else:
        EPotIrr = EPot
    EPot = min(EPotIrr, EPotMul)

    EAct = 0
    if surface_storage > 0:
        if surface_storage > EPot:
            EAct = EPot
            surface_storage = surface_storage - EAct
        else:
            EAct = surface_storage
            surface_storage = 0
            EvapWCsurf = REW
            Wstage2 = 0
            EvapZ = EvapZmin
            Evap_stage2 = False

    ToExtract = EPot - EAct
    ExtractPotStg1 = min(ToExtract, EvapWCsurf)
    if ExtractPotStg1 > 0:
        comp_sto = np.sum(Z_profile.dzsum < EvapZmin) + 1
        comp = -1
        while ExtractPotStg1 > 0 and comp < comp_sto:
            comp = comp + 1
            if Z_profile.dzsum[comp] > EvapZmin:
                factor = 1 - ((Z_profile.dzsum[comp] - EvapZmin) / Z_profile.dz[comp])
            else:
                factor = 1
            W_dry = 1000 * Z_profile.th_dry[comp] * Z_profile.dz[comp]
            W_act = 1000 * Compartment_WaterContent[comp] * Z_profile.dz[comp]
            W_ava = (W_act - W_dry) * factor
            if W_ava < 0:
                W_ava = 0
            if W_ava >= ExtractPotStg1:
                EAct = EAct + ExtractPotStg1
                W_act = W_act - ExtractPotStg1
                ToExtract = ToExtract - ExtractPotStg1
                ExtractPotStg1 = 0
            else:
                EAct = EAct + W_ava
                ExtractPotStg1 = ExtractPotStg1 - W_ava
                ToExtract = ToExtract - W_ava
                W_act = W_act - W_ava
            Compartment_WaterContent[comp] = W_act / (1000 * Z_profile.dz[comp])
        EvapWCsurf = EvapWCsurf - EAct
        if EvapWCsurf < 0 or ExtractPotStg1 > 0.0001:
            EvapWCsurf = 0
        if EvapWCsurf < 0.0001:
            Wevap_SAT, Wevap_FC, Wevap_WP, Wevap_Dry, Wevap_Act = Evap_layer_WC(Compartment_WaterContent, EvapZ, Z_profile)
            Wstage2 = round(((Wevap_Act - (Wevap_FC - REW)) / (Wevap_SAT - (Wevap_FC - REW))) * 100) / 100
            if Wstage2 < 0:
                Wstage2 = 0

    if ToExtract > 0:
        Evap_stage2 = True
        Edt = ToExtract / Evap_time_steps
        for ii in range(Evap_time_steps):
            Wevap_SAT, Wevap_FC, Wevap_WP, Wevap_Dry, Wevap_Act = Evap_layer_WC(Compartment_WaterContent, EvapZ, Z_profile)
            Wupper = Wstage2 * (Wevap_SAT - (Wevap_FC - REW)) + (Wevap_FC - REW)
            Wlower = Wevap_Dry
            Wrel = (Wevap_Act - Wlower) / (Wupper - Wlower)
            if EvapZmax > EvapZmin:
                Wcheck = Wrel_evapZ_expand * ((EvapZmax - EvapZ) / (EvapZmax - EvapZmin))
                while Wrel < Wcheck and EvapZ < EvapZmax:
                    EvapZ = EvapZ + 0.001
                    Wevap_SAT, Wevap_FC, Wevap_WP, Wevap_Dry, Wevap_Act = Evap_layer_WC(Compartment_WaterContent, EvapZ, Z_profile)
                    Wupper = Wstage2 * (Wevap_SAT - (Wevap_FC - REW)) + (Wevap_FC - REW)
                    Wlower = Wevap_Dry
                    Wrel = (Wevap_Act - Wlower) / (Wupper - Wlower)
                    Wcheck = Wrel_evapZ_expand * ((EvapZmax - EvapZ) / (EvapZmax - EvapZmin))
                Kr = ((np.exp(f_k_evp * Wrel) - 1) / (np.exp(f_k_evp) - 1))
            if Kr > 1:
                Kr = 1
            ToExtractStg2 = Kr * Edt
            comp_sto = np.sum(Z_profile.dzsum < EvapZ) + 1
            comp = -1
            while ToExtractStg2 > 0 and comp < comp_sto:
                comp = comp + 1
                if Z_profile.dzsum[comp] > EvapZ:
                    factor = 1 - ((Z_profile.dzsum[comp] - EvapZ) / Z_profile.dz[comp])
                else:
                    factor = 1
                W_dry = 1000 * Z_profile.th_dry[comp] * Z_profile.dz[comp]
                W_act = 1000 * Compartment_WaterContent[comp] * Z_profile.dz[comp]
                W_ava = (W_act - W_dry) * factor
                if W_ava >= ToExtractStg2:
                    EAct = EAct + ToExtractStg2
                    W_act = W_act - ToExtractStg2
                    ToExtract = ToExtract - ToExtractStg2
                    ToExtractStg2 = 0
                else:
                    EAct = EAct + W_ava
                    W_act = W_act - W_ava
                    ToExtractStg2 = ToExtractStg2 - W_ava
                    ToExtract = ToExtract - W_ava
                Compartment_WaterContent[comp] = W_act / (1000 * Z_profile.dz[comp])

    values["EAct"] = EAct
    values["EPot"] = EPot
    values["surface_storage"] = surface_storage
    values["EvapWCsurf"] = EvapWCsurf
    values["Wstage2"] = Wstage2
    values["EvapZ"] = EvapZ
    values["Evap_stage2"] = Evap_stage2
    values["Compartment_WaterContent"] = Compartment_WaterContent
    return state
