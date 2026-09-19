"""Daily Step 11: canopy cover development."""

import numpy as np

STEP_NUMBER = 11
STEP_NAME = "Canopy cover development"
UPDATED_STATE = ("CCiActual", "CC_NoWaterStress", "CC_Adjusted", "CCx_Adjusted", "TimeEarlySenescence", "crop_dead", "tmp_tCC")


def run(state, context, outputs=None):
    """Run Daily Step 11."""
    values = state.values
    params = context.values
    out = outputs.values if outputs is not None else params

    day = values.get("day", params.get("day"))
    ETo_today = params["ETo"][day - 1]
    growing_season = values["growing_season"]

    CCiActual = values["CCiActual"]
    CC_Adjusted = values["CC_Adjusted"]
    CC_NoWaterStress = values["CC_NoWaterStress"]
    CC_Adjusted_NoWaterStress = values["CC_Adjusted_NoWaterStress"]
    CCx_w_ns = values["CCx_w_ns"]
    CCx_Adjusted_NoWaterStress = values["CCx_Adjusted_NoWaterStress"]
    CCx_Adjusted = values["CCx_Adjusted"]
    CCxWithered = values["CCxWithered"]

    if growing_season == True:
        Z_profile = params["Z_profile"]
        Zr = values["Zr"]
        Compartment_WaterContent = values["Compartment_WaterContent"]
        Soil_top_layer = params["Soil_top_layer"]
        RootMin = params["RootMin"]
        AnaeroPoint = params["AnaeroPoint"]
        root_zone_WC = params["root_zone_WC"]
        water_stress = params["water_stress"]
        crop_p_up = params["crop_p_up"]
        crop_p_lo = params["crop_p_lo"]
        f_ETadj = params["f_ETadj"]
        beta = params["beta"]
        fshape_w = params["fshape_w"]
        GDD_now = values["GDD_now"]
        Delayed_GDDays = values["Delayed_GDDays"]
        GDD_daily = params["GDD_daily"]
        DAP = values["DAP"]
        DaysToEmergence = params["DaysToEmergence"]
        CCo = params["CCo"]
        CCx = params["CCx"]
        CGC = params["CGC"]
        GDDays_ToEmergence = params["GDDays_ToEmergence"]
        GDDays_ToMaxCanopy = params["GDDays_ToMaxCanopy"]
        GDDays_ToSenescence = params["GDDays_ToSenescence"]
        GDDays_ToMaturity = params["GDDays_ToMaturity"]
        GDDays_FinalCCx = params["GDDays_FinalCCx"]
        CDC = params["CDC"]
        CC_development_growth = params["CC_development_growth"]
        CC_development_decline = params["CC_development_decline"]
        adjust_CCx = params["adjust_CCx"]
        cc_required_time = params["cc_required_time"]
        LengthCanopyDecline = params["LengthCanopyDecline"]
        update_CCx_CDC = params["update_CCx_CDC"]
        No_More_Crop = values["No_More_Crop"]
        CCo_Adjusted = values["CCo_Adjusted"]
        Protected_Seed = values["Protected_Seed"]
        TimeEarlySenescence = values["TimeEarlySenescence"]
        crop_dead = values["crop_dead"]
        CCx_early_sen = values["CCx_early_sen"]
        EvapLimitON = values["EvapLimitON"]
        SumEToStress = values["SumEToStress"]
        SumEToDelaySenescence = params["SumEToDelaySenescence"]
        CC_dormant = params["CC_dormant"]
        CGCadj_sum = out["CGCadj_sum"]

        _, root_zone_depletion_Zt, root_zone_depletion_Rz, taw_Zt, taw_Rz, _, _, _, _, _, _, _, _, _, _, _ = root_zone_WC(
            Z_profile,
            Zr,
            Compartment_WaterContent,
            Soil_top_layer,
            RootMin,
            AnaeroPoint,
        )
        if (root_zone_depletion_Rz / taw_Rz) <= (root_zone_depletion_Zt / taw_Zt):
            root_zone_depletion = root_zone_depletion_Rz
            taw_tmp = taw_Rz
        else:
            root_zone_depletion = root_zone_depletion_Zt
            taw_tmp = taw_Zt
        with_beta = True
        Ks = water_stress(crop_p_up, crop_p_lo, f_ETadj, with_beta, beta, fshape_w, root_zone_depletion, TimeEarlySenescence, ETo_today, taw_tmp)[0]
        WS_Expansion, WS_Stomata, WS_Senescence, WS_Pollination, WS_Stomata_Tr = Ks[0], Ks[1], Ks[2], Ks[3], Ks[4]

        tCCadj = GDD_now - Delayed_GDDays
        dtCC = GDD_daily[DAP]
        tmp_tCC = values.get("tmp_tCC", tCCadj - GDDays_ToEmergence)
        CC_NoWaterStress_pre = np.copy(CC_NoWaterStress)
        if DAP == DaysToEmergence:
            CCiPrev = CCo
        else:
            CCiPrev = np.copy(CCiActual)
        if tCCadj < GDDays_ToEmergence:
            CCiPrev = np.copy(CCo)
        CCx_Adjusted_pre = CCx_Adjusted
        TimeEarlySenescence_pre = TimeEarlySenescence
        crop_dead_pre = crop_dead
        CCxWithered_pre = CCxWithered
        Protected_Seed_pre = Protected_Seed
        if tCCadj <= GDDays_ToMaxCanopy:
            CCxSFCD = CCx
        else:
            if tCCadj < GDDays_ToSenescence:
                CCxSFCD = CC_development_growth(CCo, CCx, CGC, GDD_now - Delayed_GDDays - GDDays_ToEmergence)
            else:
                CCxSFCD = CCx

        if tCCadj < GDDays_ToEmergence or ((round(tCCadj) > GDDays_ToMaturity)):
            CC_NoWaterStress = 0
        elif tCCadj < GDDays_ToSenescence:
            tmp_tCC = tCCadj - GDDays_ToEmergence
            CC_NoWaterStress = CC_development_growth(CCo, CCx, CGC, tmp_tCC)
            CCx_Adjusted_NoWaterStress = CC_NoWaterStress
        elif tCCadj >= GDDays_ToSenescence:
            CCx_w_ns = CCx_Adjusted_NoWaterStress
            if tCCadj < GDDays_ToSenescence:
                CC_NoWaterStress = CC_NoWaterStress_pre
                CCx_Adjusted_NoWaterStress = CC_NoWaterStress
            else:
                CC_NoWaterStress = CC_development_decline(CCx, CCo, CDC, CGC, tmp_tCC, GDDays_ToSenescence, GDDays_ToEmergence)

        if No_More_Crop == False:
            if tCCadj < GDDays_ToEmergence or round(tCCadj) > GDDays_ToMaturity:
                CCiActual = 0
                CCo_Adjusted = CCo
            elif tCCadj < GDDays_FinalCCx:
                if ((CCiPrev <= CCo_Adjusted) or (tCCadj <= dtCC) or ((Protected_Seed_pre == True) and (CCiPrev <= (1.25 * CCo_Adjusted)))):
                    if Protected_Seed_pre == True:
                        tmp_tCC = tCCadj - GDDays_ToEmergence
                        CCiActual = CC_development_growth(CCo, CCx, CGC, tmp_tCC)
                        if CCiActual > 1.25 * CCo_Adjusted:
                            Protected_Seed = False
                    else:
                        CCiActual = CCo_Adjusted * np.exp(CGC * dtCC)
                else:
                    if CCiPrev < 0.97999 * CCx:
                        CGC_adj = CGC * WS_Expansion
                        CGCadj_sum[day - 1] = CGC_adj
                        if CGC_adj > 0:
                            CCx_Adjusted_temp = adjust_CCx(CCiPrev, CCo_Adjusted, CCx, CGC_adj, CDC, dtCC, tCCadj, GDDays_FinalCCx, CCx)
                            if CCx_Adjusted_temp < 0:
                                CCiActual = CCiPrev
                            elif abs(CCiPrev - (0.97999 * CCx)) < 0.001:
                                tmp_tCC = tCCadj - GDDays_ToEmergence
                                CCiActual = CC_development_growth(CCo, CCx, CGC, tmp_tCC)
                            else:
                                tReq = cc_required_time(CCiPrev, CCo_Adjusted, CCx_Adjusted_temp, CGC_adj, CDC, "CGC")
                                if tReq >= 0:
                                    tmp_tCC = tReq + dtCC
                                    CCiActual = CC_development_growth(CCo_Adjusted, CCx_Adjusted_temp, CGC_adj, tmp_tCC)
                                else:
                                    CCiActual = CCiPrev
                        else:
                            CCiActual = CCiPrev
                            if CCiActual > CCo_Adjusted:
                                CCo_Adjusted = CCo
                            else:
                                CCo_Adjusted = CCiActual
                    else:
                        tmp_tCC = tCCadj - GDDays_ToEmergence
                        CCiActual = CC_development_growth(CCo, CCx, CGC, tmp_tCC)
                        CCo_Adjusted = CCo
                if CCiActual > CCx_Adjusted_pre:
                    CCx_Adjusted = CCiActual
            elif tCCadj >= GDDays_FinalCCx:
                if CCx_Adjusted < 0:
                    CCx_Adjusted = CCiPrev
                if tCCadj < GDDays_ToSenescence:
                    CCiActual = CC_development_growth(CCo, CCx_Adjusted, CGC, GDD_now - Delayed_GDDays - GDDays_ToEmergence)
                    if CCx_Adjusted > CCx * 0.97999:
                        CCiActual = CC_development_growth(CCo, CCx, CGC, GDD_now - Delayed_GDDays - GDDays_ToEmergence)
                        CCx_Adjusted = CCiActual
                    else:
                        CCiActual = CC_development_growth(CCo, CCx_Adjusted, CGC, GDD_now - Delayed_GDDays - GDDays_ToEmergence)
                else:
                    if CCx_Adjusted > CCx:
                        CCx_Adjusted = np.copy(CCx)
                    if CCx_Adjusted < 0.01:
                        CCiActual = 0
                    else:
                        CDCadj = CDC * ((CCx_Adjusted + 2.29) / (CCx + 2.29))
                        if tCCadj < (GDDays_ToSenescence + LengthCanopyDecline(CCx_Adjusted, CDCadj)):
                            CCiActual = CCx_Adjusted * (1 - 0.05 * (np.exp((tCCadj - GDDays_ToSenescence) * 3.33 * CDCadj / (CCx_Adjusted + 2.29)) - 1))
                        else:
                            CCiActual = 0
            if tCCadj >= GDDays_ToEmergence:
                if tCCadj < GDDays_ToSenescence or TimeEarlySenescence_pre > 0:
                    if WS_Senescence < 1 and Protected_Seed == False:
                        EvapLimitON = True
                        if TimeEarlySenescence_pre == 0:
                            CCx_early_sen = CCiActual
                        TimeEarlySenescence = TimeEarlySenescence_pre + dtCC
                        crop_p_lo_sen_tmp = 0.999
                        crop_p_up_sen_tmp = crop_p_up[2] + f_ETadj * (0.04 * (5.0 - ETo_today)) * (np.log10(10.0 - 9.0 * crop_p_up[2]))
                        if root_zone_depletion <= crop_p_up_sen_tmp * taw_tmp:
                            Drel_sen_tmp = 0
                        elif (root_zone_depletion > crop_p_up_sen_tmp * taw_tmp) and (root_zone_depletion < crop_p_lo_sen_tmp * taw_tmp):
                            Drel_sen_tmp = (root_zone_depletion / taw_tmp - crop_p_up_sen_tmp) / (crop_p_lo_sen_tmp - crop_p_up_sen_tmp)
                        elif (root_zone_depletion >= crop_p_lo_sen_tmp * taw_tmp):
                            Drel_sen_tmp = 1
                        WS_Senescence = 1 - ((np.exp(Drel_sen_tmp * fshape_w[2]) - 1) / (np.exp(fshape_w[2]) - 1))
                        if WS_Senescence > 0.99999:
                            CDCadj = 0.0001
                        else:
                            CDCadj = (1 - (WS_Senescence ** 8)) * CDC * ((CCxSFCD + 2.29) / (CCx + 2.29))
                        if CCx_early_sen < 0.001:
                            if SumEToStress > SumEToDelaySenescence:
                                CCsen = 0
                            else:
                                if CC_dormant > CCo:
                                    CCsen = CCo + (1 - SumEToStress / SumEToDelaySenescence) * (CC_dormant - CCo)
                                else:
                                    CCsen = CCo
                        else:
                            if (TimeEarlySenescence * CDCadj * 3.33 / (CCx_early_sen + 2.29)) > 100 or CCiPrev >= 1.05 * CCx_early_sen:
                                if SumEToStress > SumEToDelaySenescence:
                                    CCsen = 0
                                else:
                                    if CC_dormant > CCo:
                                        CCsen = CCo + (1 - SumEToStress / SumEToDelaySenescence) * (CC_dormant - CCo)
                                    else:
                                        CCsen = CCo
                            else:
                                tReq = (np.log(1 + (1 - CCiPrev / CCx_early_sen) / 0.05)) / (
                                    CDCadj * 3.33 / (CCx_early_sen + 2.29)
                                )
                                tmp_tCC = tReq + dtCC
                                CCsen = CCx_early_sen * (1 - 0.05 * (np.exp(tmp_tCC * ((CDCadj * 3.33) / (CCx_early_sen + 2.29))) - 1))
                            if CCsen < 0:
                                CCsen = 0
                            if SumEToDelaySenescence > 0 and SumEToStress <= SumEToDelaySenescence:
                                if CCsen < CCo or CCsen < CC_dormant:
                                    if CC_dormant > CCo:
                                        CCsen = CCo + (1 - SumEToStress / SumEToDelaySenescence) * (CC_dormant - CCo)
                                    else:
                                        CCsen = CCo
                        if tCCadj < GDDays_ToSenescence:
                            if CCsen > CCx:
                                CCsen = CCx
                            CCiActual = CCsen
                            if CCiActual > CCiPrev:
                                CCiActual = CCiPrev
                            CCx_Adjusted = CCiActual
                            if CCiActual < CCo:
                                CCo_Adjusted = CCiActual
                            else:
                                CCo_Adjusted = CCo
                        else:
                            if CCsen < CCiActual:
                                CCiActual = CCsen
                        if (round(10000 * CCsen) <= round(10000 * CC_dormant)) or (round(10000 * CCsen) <= round(10000 * CCo)):
                            SumEToStress = SumEToStress + ETo_today
                    else:
                        if (tCCadj > GDDays_ToSenescence) and (TimeEarlySenescence_pre > 0):
                            tmp_tCC = tCCadj - dtCC - GDDays_ToSenescence
                            CCx_Adjusted_temp, CDCadj = update_CCx_CDC(CCiPrev, CDC, CCx, tmp_tCC)
                            CCx_Adjusted = CCx_Adjusted_temp
                            tmp_tCC = tCCadj - GDDays_ToSenescence
                            CCiActual = CC_development_decline(CCx_Adjusted_temp, CCo, CDCadj, CGC, tCCadj, GDDays_ToSenescence, GDDays_ToEmergence)
                        TimeEarlySenescence = 0
                        SumEToStress = 0
                    if CCiActual > CCxWithered_pre:
                        CCxWithered = CCiActual
            if CC_NoWaterStress < CCiActual:
                CC_NoWaterStress = CCiActual
                if tCCadj < GDDays_FinalCCx:
                    CCx_Adjusted_NoWaterStress = CC_NoWaterStress
            CC_Adjusted = (1.72 * CCiActual) - (CCiActual ** 2) + (0.3 * (CCiActual ** 3))
            if CC_Adjusted > 1:
                CC_Adjusted = 1
            elif CC_Adjusted < 0:
                CC_Adjusted = 0
            CC_Adjusted_NoWaterStress = ((1.72 * CC_NoWaterStress) - (CC_NoWaterStress ** 2) + (0.3 * (CC_NoWaterStress ** 3)))
            if CC_Adjusted_NoWaterStress > 1:
                CC_Adjusted_NoWaterStress = 1
            elif CC_Adjusted_NoWaterStress < 0:
                CC_Adjusted_NoWaterStress = 0

        values["CCo_Adjusted"] = CCo_Adjusted
        values["Protected_Seed"] = Protected_Seed
        values["TimeEarlySenescence"] = TimeEarlySenescence
        values["crop_dead"] = crop_dead
        values["CCx_early_sen"] = CCx_early_sen
        values["EvapLimitON"] = EvapLimitON
        values["SumEToStress"] = SumEToStress
        values["with_beta"] = with_beta
        values["CCiPrev"] = CCiPrev
        values["tmp_tCC"] = tmp_tCC

    else:
        CCiActual = 0
        CC_Adjusted = 0
        CC_NoWaterStress = 0
        CC_Adjusted_NoWaterStress = 0
        CCx_w_ns = 0
        CCx_Adjusted_NoWaterStress = 0
        if day >= values["harvest_date"]:
            CCx_Adjusted = 0
        if day >= values["harvest_date"] and params["CCiActual_sum"][values["harvest_date"] - 2] > values["CC_after_harvest"]:
            CCxWithered = 0

    values["CCiActual"] = CCiActual
    values["CC_Adjusted"] = CC_Adjusted
    values["CC_NoWaterStress"] = CC_NoWaterStress
    values["CC_Adjusted_NoWaterStress"] = CC_Adjusted_NoWaterStress
    values["CCx_w_ns"] = CCx_w_ns
    values["CCx_Adjusted_NoWaterStress"] = CCx_Adjusted_NoWaterStress
    values["CCx_Adjusted"] = CCx_Adjusted
    values["CCxWithered"] = CCxWithered
    out["CCxWithered_sum"][day - 1] = CCxWithered
    out["CCx_Adjusted_sum"][day - 1] = CCx_Adjusted
    return state
