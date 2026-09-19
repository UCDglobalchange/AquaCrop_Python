"""Daily Step 13: transpiration."""

import numpy as np

STEP_NUMBER = 13
STEP_NAME = "Transpiration"
UPDATED_STATE = ("Tr", "TrAct", "TrPot0", "Compartment_WaterContent", "Tr_ratio", "IrrNet")


def run(state, context, outputs=None):
    """Run Daily Step 13."""
    values = state.values
    params = context.values
    out = outputs.values if outputs is not None else params

    day = params.get("day", values.get("day"))
    growing_season = values["growing_season"]
    SumWaBal_Tpot = values["SumWaBal_Tpot"]
    SumWaBal_Tact = values["SumWaBal_Tact"]
    Kctrx_NS = values.get("Kctrx_NS", 0)
    KsCold = values.get("KsCold", 1)

    if growing_season == True:
        DAP = values["DAP"]
        GDD = params["GDD"]
        GDD_daily = params["GDD_daily"]
        calculate_DAP = params["calculate_DAP"]
        DelayedDays = params["DelayedDays"]
        DaysToMaxCanopy = params["DaysToMaxCanopy"]
        age_days_ns = values.get("age_days_ns", 0)
        KcTop = params["KcTop"]
        KcDecline = params["KcDecline"]
        CC_NoWaterStress = values["CC_NoWaterStress"]
        CO2i = params["CO2i"]
        CO2Ref = params["CO2Ref"]
        CC_Adjusted_NoWaterStress = values["CC_Adjusted_NoWaterStress"]
        ETo_today = values["ETo_today"]
        CCx_w_ns = values["CCx_w_ns"]
        f_a_Tr = params["f_a_Tr"]
        DayLastCut = params["DayLastCut"]
        CCxWithered = values["CCxWithered"]
        CC_Adjusted = values["CC_Adjusted"]
        CCiActual = values["CCiActual"]
        TrColdStress = params["TrColdStress"]
        GDtranspLow = params["GDtranspLow"]
        GDD_lo = params["GDD_lo"]
        Calculate_KsCold = params["Calculate_KsCold"]
        roundc = params["roundc"]
        Zr = values["Zr"]
        surface_storage = values["surface_storage"]
        day_submerged = values["day_submerged"]
        Days_aer_lag = params["Days_aer_lag"]
        Z_profile = params["Z_profile"]
        aer_days_comp = values["aer_days_comp"]
        root_zone_WC = params["root_zone_WC"]
        Compartment_WaterContent = values["Compartment_WaterContent"]
        Soil_top_layer = params["Soil_top_layer"]
        RootMin = params["RootMin"]
        AnaeroPoint = params["AnaeroPoint"]
        water_stress = params["water_stress"]
        crop_p_up = params["crop_p_up"]
        crop_p_lo = params["crop_p_lo"]
        f_ETadj = params["f_ETadj"]
        with_beta = values["with_beta"]
        beta = params["beta"]
        fshape_w = params["fshape_w"]
        TimeEarlySenescence = values["TimeEarlySenescence"]
        aeration_stress = params["aeration_stress"]
        aer_days = values["aer_days"]
        IrrMethod = values["IrrMethod"]
        Soil_nComp = params["Soil_nComp"]
        SxTop = params["SxTop"]
        SxBot = params["SxBot"]
        S_cor = params["S_cor"]
        IrrNet = values["IrrNet"]
        Irr_net_cum = values["Irr_net_cum"]
        NetIrrSMT = params["NetIrrSMT"]
        CCiPrev = values["CCiPrev"]
        Tr_ratio = values["Tr_ratio"]

        Compartment_WaterContent_initial = np.copy(Compartment_WaterContent)
        tAdj = calculate_DAP(DAP, GDD[DAP], GDD_daily, GDD, DelayedDays)
        if tAdj > DaysToMaxCanopy:
            age_days_ns = tAdj - DaysToMaxCanopy
        if age_days_ns > 5:
            Kctrx_NS = KcTop - ((age_days_ns - 5) * (KcDecline / 100)) * CC_NoWaterStress
        else:
            Kctrx_NS = KcTop
        if CO2i > CO2Ref:
            Kctrx_NS = Kctrx_NS * (1 - 0.05 * ((CO2i - CO2Ref) / (550 - CO2Ref)))
        TrPot_NS = Kctrx_NS * (CC_Adjusted_NoWaterStress) * ETo_today
        if CC_NoWaterStress < CCx_w_ns:
            if CCx_w_ns > 0.001 and CC_NoWaterStress > 0.001:
                TrPot_NS = TrPot_NS * ((CC_NoWaterStress / CCx_w_ns) ** f_a_Tr)

        tAdj = calculate_DAP(DAP, GDD[DAP], GDD_daily, GDD, DelayedDays)
        if tAdj - DayLastCut > DaysToMaxCanopy + 5:
            Kctrx = KcTop - (tAdj - DayLastCut - (DaysToMaxCanopy + 5)) * (KcDecline / 100) * CCxWithered
        else:
            Kctrx = KcTop
        if CO2i > CO2Ref:
            Kctrx = Kctrx * (1 - 0.05 * ((CO2i - CO2Ref) / (550 - CO2Ref)))
        TrPot0 = Kctrx * (CC_Adjusted) * ETo_today
        if CCiActual < CCxWithered:
            if CCxWithered > 0.01 and CCiActual > 0.001:
                TrPot0 = TrPot0 * ((CCiActual / CCxWithered) ** f_a_Tr)

        GDD_today = GDD_daily[DAP]
        if TrColdStress == False:
            KsCold = 1
        elif TrColdStress == True:
            if GDD_today >= GDtranspLow:
                KsCold = 1
            elif GDD_today <= GDD_lo:
                KsCold = 0
            else:
                KsCold = Calculate_KsCold(GDD_lo, GDtranspLow, GDD_today)
        TrPot0 = TrPot0 * KsCold
        TrPot_NS = TrPot_NS * KsCold
        out["TrPot0_sum"][day - 1] = TrPot0

        if roundc(CCiActual * 1000) > 0 and Zr > 0.0001:
            if surface_storage > 0 and day_submerged < Days_aer_lag:
                day_submerged = day_submerged + 1
                for ii in range(len(Z_profile.dz)):
                    aer_days_comp[ii] = aer_days_comp[ii] + 1
                    if aer_days_comp[ii] > Days_aer_lag:
                        aer_days_comp[ii] = Days_aer_lag
                fSub = 1 - day_submerged / Days_aer_lag
                if surface_storage > fSub * TrPot0:
                    surface_storage = surface_storage - (fSub * TrPot0)
                    TrAct0 = fSub * TrPot0
                else:
                    TrAct0 = surface_storage - 0.1
                    surface_storage = 0.1
                if TrAct0 < fSub * TrPot0:
                    TrPot = fSub * TrPot0 - TrAct0
                else:
                    TrPot = 0
            else:
                TrPot = TrPot0
                TrAct0 = 0

            if TrPot == 0:
                TrAct = 0
            else:
                (
                    RootZoneWC_Actual_Rz,
                    thRZ_root_Deple_Zt_tmp,
                    thRZ_root_Deple_Rz_tmp,
                    thRZ_taw_Zt_tmp,
                    thRZ_taw_Rz_tmp,
                    thRZ_Act_tmp,
                    thRZ_S_tmp,
                    thRZ_FC_tmp,
                    thRZ_WP_tmp,
                    thRZ_Dry_tmp,
                    thRZ_Aer_tmp,
                    RootZoneWC_FC_Rz,
                    WrWP_Rz,
                    RootZoneWC_Actual_Ztop,
                    RootZoneWC_FC_Ztop,
                    RootZoneWC_WP_Ztop,
                ) = root_zone_WC(Z_profile, Zr, Compartment_WaterContent, Soil_top_layer, RootMin, AnaeroPoint)
                if (thRZ_root_Deple_Rz_tmp / thRZ_taw_Rz_tmp) <= (thRZ_root_Deple_Zt_tmp / thRZ_taw_Zt_tmp):
                    root_zone_depletion = thRZ_root_Deple_Rz_tmp
                    taw_tmp = thRZ_taw_Rz_tmp
                    RootZoneWC_Actual_tmp = RootZoneWC_Actual_Rz
                    RootZoneWC_FC_tmp = RootZoneWC_FC_Rz
                    WrWP_tmp = WrWP_Rz
                else:
                    root_zone_depletion = thRZ_root_Deple_Zt_tmp
                    taw_tmp = thRZ_taw_Zt_tmp
                    RootZoneWC_Actual_tmp = RootZoneWC_Actual_Ztop
                    RootZoneWC_FC_tmp = RootZoneWC_FC_Ztop
                    WrWP_tmp = RootZoneWC_WP_Ztop
                crop_pActStom_tmp = water_stress(crop_p_up, crop_p_lo, f_ETadj, with_beta, beta, fshape_w, root_zone_depletion, TimeEarlySenescence, ETo_today, taw_tmp)[1][1]
                if RootZoneWC_Actual_tmp < 0.999 * (RootZoneWC_FC_tmp - (RootZoneWC_FC_tmp - WrWP_tmp) * crop_pActStom_tmp):
                    Ks_tmp = water_stress(crop_p_up, crop_p_lo, f_ETadj, with_beta, beta, fshape_w, root_zone_depletion, TimeEarlySenescence, ETo_today, taw_tmp)[0]
                else:
                    Ks_tmp = np.zeros(6)
                    Ks_tmp[:] = 1
                water_stress_coef_sto_lin_tmp = Ks_tmp[4]

                Ksa_Aer, aer_days = aeration_stress(aer_days, Days_aer_lag, thRZ_Act_tmp, thRZ_Aer_tmp, thRZ_S_tmp)
                Ks = min(Ksa_Aer, water_stress_coef_sto_lin_tmp)

                if IrrMethod != 4:
                    TrPot = TrPot * Ks
                rootdepth = max(Zr, RootMin)
                comp_sto = min(np.sum(Z_profile.dzsum < rootdepth) + 1, int(Soil_nComp))
                RootFact = np.zeros(int(Soil_nComp))
                for ii in range(comp_sto):
                    if Z_profile.dzsum[ii] > rootdepth:
                        frac_value_tmp = rootdepth - (Z_profile.dzsum[ii] - Z_profile.dz[ii])
                        RootFact[ii] = frac_value_tmp / Z_profile.dz[ii]
                    else:
                        RootFact[ii] = 1

                SxComp = np.zeros(int(Soil_nComp))
                if IrrMethod == 4:
                    for ii in range(comp_sto):
                        SxComp[ii] = (SxTop + SxBot) / 2
                else:
                    SxCompBot = SxTop
                    for ii in range(comp_sto):
                        SxCompTop = SxCompBot
                        if Z_profile.dzsum[ii] <= rootdepth:
                            SxCompBot = SxBot * S_cor + ((SxTop - SxBot * S_cor) * (rootdepth - Z_profile.dzsum[ii]) / rootdepth)
                        else:
                            SxCompBot = SxBot * S_cor
                        SxComp[ii] = (SxCompTop + SxCompBot) / 2
                        if SxComp[ii] > 0.06:
                            SxComp[ii] = 0.06

                ToExtract = TrPot
                comp = -1
                TrAct = 0
                while ToExtract > 0 and comp < (comp_sto - 1):
                    comp = comp + 1
                    thTAW = Z_profile.th_FC[comp] - Z_profile.th_WP[comp]
                    P_up_sto_tmp = crop_p_up[1] + f_ETadj * (0.04 * (5 - ETo_today)) * (np.log10(10 - 9 * crop_p_up[1]))
                    thCrit = Z_profile.th_FC[comp] - thTAW * P_up_sto_tmp
                    if Compartment_WaterContent[comp] >= thCrit:
                        KsComp = 1
                    elif Compartment_WaterContent[comp] > Z_profile.th_WP[comp]:
                        Wrel = (Z_profile.th_FC[comp] - Compartment_WaterContent[comp]) / (Z_profile.th_FC[comp] - Z_profile.th_WP[comp])
                        pRel = (Wrel - P_up_sto_tmp) / (crop_p_lo[1] - P_up_sto_tmp)
                        if pRel <= 0:
                            KsComp = 1
                        elif pRel >= 1:
                            KsComp = 0
                        else:
                            KsComp = 1 - ((np.exp(pRel * fshape_w[1]) - 1) / (np.exp(fshape_w[1]) - 1))
                        if KsComp > 1:
                            KsComp = 1
                        elif KsComp < 0:
                            KsComp = 0
                    else:
                        KsComp = 0
                    if day_submerged >= Days_aer_lag:
                        AerComp = 0
                    elif Compartment_WaterContent[comp] > (Z_profile.th_SAT[comp] - (AnaeroPoint / 100)):
                        aer_days_comp[comp] = aer_days_comp[comp] + 1
                        if aer_days_comp[comp] >= Days_aer_lag:
                            aer_days_comp[comp] = Days_aer_lag
                            fAer = 0
                        else:
                            fAer = 1
                        AerComp = (Z_profile.th_SAT[comp] - Compartment_WaterContent[comp]) / (Z_profile.th_SAT[comp] - (Z_profile.th_SAT[comp] - (AnaeroPoint / 100)))
                        if AerComp < 0:
                            AerComp = 0
                        AerComp = (fAer + (aer_days_comp[comp] - 1) * AerComp) / (fAer + aer_days_comp[comp] - 1)
                    else:
                        AerComp = 1
                        aer_days_comp[comp] = 0

                    ThToExtract = (ToExtract / 1000) / Z_profile.dz[comp]
                    if IrrMethod == 4:
                        Sink = AerComp * SxComp[comp] * RootFact[comp]
                    else:
                        if KsComp == AerComp:
                            Sink = KsComp * SxComp[comp] * RootFact[comp]
                        else:
                            Sink = min(KsComp, AerComp) * SxComp[comp] * RootFact[comp]

                    if ThToExtract < Sink:
                        Sink = ThToExtract
                    if (Compartment_WaterContent_initial[comp] - Sink) < Z_profile.th_dry[comp]:
                        Sink = Compartment_WaterContent_initial[comp] - Z_profile.th_dry[comp]
                        if Sink < 0:
                            Sink = 0
                    Compartment_WaterContent[comp] = Compartment_WaterContent_initial[comp] - Sink

                    ToExtract = ToExtract - (Sink * 1000 * Z_profile.dz[comp])
                    TrAct = TrAct + (Sink * 1000 * Z_profile.dz[comp])

                if IrrMethod == 4 and TrPot > 0:
                    IrrNet = 0
                    _, thRZ_root_Deple_Zt_tmp, thRZ_root_Deple_Rz_tmp, thRZ_taw_Zt_tmp, thRZ_taw_Rz_tmp, thRZ_Act_tmp, thRZ_S_tmp, thRZ_FC_tmp, thRZ_WP_tmp, thRZ_Dry_tmp, thRZ_Aer_tmp, _, _, _, _, _ = root_zone_WC(Z_profile, Zr, Compartment_WaterContent, Soil_top_layer, RootMin, AnaeroPoint)
                    Depletion = thRZ_root_Deple_Rz_tmp
                    Taw = thRZ_taw_Rz_tmp
                    thCrit = thRZ_FC_tmp - ((NetIrrSMT / 100) * crop_p_up[1] * (thRZ_FC_tmp - thRZ_WP_tmp))
                    if thRZ_Act_tmp < thCrit:
                        prelayer = 0
                        for ii in range(comp_sto):
                            layeri = Z_profile.Layer[ii]
                            if layeri > prelayer:
                                thCrit = Z_profile.th_FC[ii] - ((NetIrrSMT / 100) * crop_p_up[1] * (Z_profile.th_FC[ii] - Z_profile.th_WP[ii]))
                                preplayer = layeri
                            dWC = RootFact[ii] * (thCrit - Compartment_WaterContent[ii]) * 1000 * Z_profile.dz[ii]
                            Compartment_WaterContent[ii] = Compartment_WaterContent[ii] + (dWC / (1000 * Z_profile.dz[ii]))
                            IrrNet = IrrNet + dWC
                    Irr_net_cum = Irr_net_cum + IrrNet
                    values["Depletion"] = Depletion
                    values["Taw"] = Taw
                elif IrrMethod == 4 and TrPot <= 0:
                    IrrNet = 0
                else:
                    IrrNet = 0
                    Irr_net_cum = 0
                TrAct = TrAct + TrAct0
        else:
            TrAct = 0

        if (CCiActual - CCiPrev) > 0.005 and TrAct == 0:
            CCiActual = CCiPrev
        if TrPot0 > 0:
            if TrAct < TrPot0:
                Tr_ratio = TrAct / TrPot0
            else:
                Tr_ratio = 1
        else:
            Tr_ratio = 1
        if Tr_ratio < 0:
            Tr_ratio = 0
        elif Tr_ratio > 1:
            Tr_ratio = 1
        values["CCiActual"] = CCiActual
        values["Compartment_WaterContent"] = Compartment_WaterContent
        values["surface_storage"] = surface_storage
        values["day_submerged"] = day_submerged
        values["aer_days_comp"] = aer_days_comp
        values["aer_days"] = aer_days
        values["age_days_ns"] = age_days_ns
    else:
        TrAct = 0
        TrPot0 = 0
        TrPot_NS = 0
        IrrNet = 0
        Irr_net_cum = 0

    Tr_pot_irri = TrPot0
    Tr = TrAct
    SumWaBal_Tpot = SumWaBal_Tpot + TrPot0
    SumWaBal_Tact = SumWaBal_Tact + TrAct

    values["TrAct"] = TrAct
    values["TrPot0"] = TrPot0
    values["TrPot_NS"] = TrPot_NS
    values["IrrNet"] = IrrNet
    values["Irr_net_cum"] = Irr_net_cum
    values["Tr_pot_irri"] = Tr_pot_irri
    values["Tr"] = Tr
    values["Tr_ratio"] = values.get("Tr_ratio", 1) if growing_season != True else Tr_ratio
    values["SumWaBal_Tpot"] = SumWaBal_Tpot
    values["SumWaBal_Tact"] = SumWaBal_Tact
    values["Kctrx_NS"] = Kctrx_NS
    values["KsCold"] = KsCold
    return state
