"""Shared AquaCrop calculation helpers used by yearly and daily pipelines."""

import datetime
import math

import numpy as np


def days_since_1901(year, day_of_year):
    target_date = datetime.datetime(year, 1, 1) + datetime.timedelta(days=day_of_year - 1)
    start_date = datetime.datetime(1901, 1, 1)
    days_difference = (target_date - start_date).days + 1
    return days_difference


def roundc_int32(x):
    """Commercial rounding to the nearest 32-bit integer."""
    epsilon = np.finfo(float).eps

    if abs(x - math.floor(x) - 0.5) < epsilon:
        if x > 0:
            if abs(int(x)) % 2 == 0:
                y = math.floor(x)
            else:
                y = math.ceil(x)
        else:
            if abs(int(x)) % 2 == 0:
                y = math.ceil(x)
            else:
                y = math.floor(x)
    else:
        y = round(x)

    return np.int32(y)


def roundc(x):
    if abs(x - math.floor(x) - 0.5) < np.finfo(float).eps:
        if math.floor(x) % 2 == 0:
            return math.floor(x)
        return math.ceil(x)
    return round(x)


def water_stress(crop_p_up, crop_p_lo, f_ETadj, with_beta, beta, fshape_w, Dr, TimeEarlySenescence, et0, taw):
    nstress = len(crop_p_up)
    p_up = np.ones(nstress) * crop_p_up
    p_lo = np.ones(nstress) * crop_p_lo
    for ii in range(3):
        p_up[ii] = p_up[ii] + f_ETadj * (0.04 * (5.0 - et0)) * (np.log10(10.0 - 9.0 * p_up[ii]))
        p_lo[ii] = p_lo[ii] + f_ETadj * (0.04 * (5.0 - et0)) * (np.log10(10.0 - 9.0 * p_lo[ii]))
    if (with_beta == True) and (TimeEarlySenescence > 0):
        p_up[2] = p_up[2] * (1.0 - beta / 100.0)
    p_up = np.maximum(p_up, np.zeros(4))
    p_lo = np.maximum(p_lo, np.zeros(4))
    p_up = np.minimum(p_up, np.ones(4))
    p_lo = np.minimum(p_lo, np.ones(4))
    Drel = np.zeros(nstress)
    for ii in range(nstress):
        if Dr <= (p_up[ii] * taw):
            Drel[ii] = 0
        elif (Dr > (p_up[ii] * taw)) and (Dr < (p_lo[ii] * taw)):
            Drel[ii] = (Dr / taw - p_up[ii]) / (p_lo[ii] - p_up[ii])
        elif Dr >= (p_lo[ii] * taw):
            Drel[ii] = 1
    Ks = np.ones(5)
    for ii in range(3):
        Ks[ii] = 1 - ((np.exp(Drel[ii] * fshape_w[ii]) - 1) / (np.exp(fshape_w[ii]) - 1))
    Ks[3] = 1 - (np.exp(Drel[3] * 0.01) - 1) / (np.exp(0.01) - 1)
    Ks[4] = 1 - (np.exp(Drel[1] * 0.01) - 1) / (np.exp(0.01) - 1)
    return (Ks, p_up, p_lo)


def gravel_mass_to_vol(Por_percent, GravelMass_percent):
    MineralBD = 2.65
    if GravelMass_percent > 0:
        MatrixBD = MineralBD * (1 - Por_percent / 100)
        SoilBD = 100 / (GravelMass_percent / MineralBD + (100 - GravelMass_percent) / MatrixBD)
        Gravel_vol = GravelMass_percent * (SoilBD / MineralBD)
    else:
        Gravel_vol = 0
    return Gravel_vol


def root_zone_WC(Z_profile, Zr, Compartment_WaterContent, Soil_zTop, RootMin, AnaeroPoint, GravelMass_percent=0):
    rootdepth = np.maximum(Zr, RootMin)
    comp_sto = np.argwhere(np.array(Z_profile.dzsum) >= rootdepth).flatten()[0]

    RootZoneWC_Actual = 0
    RootZoneWC_SAT = 0
    RootZoneWC_FC = 0
    WrWP = 0
    WrDry = 0
    WrAer = 0

    for ii in range(comp_sto + 1):
        if Z_profile.dzsum[ii] <= rootdepth:
            factor = 1
        else:
            frac_value = rootdepth - (Z_profile.dzsum[ii] - Z_profile.dz[ii])
            if frac_value > 0:
                factor = frac_value / Z_profile.dz[ii]
            else:
                factor = 0
        Gravel_vol = gravel_mass_to_vol(Z_profile.th_SAT[ii], GravelMass_percent)

        RootZoneWC_Actual = RootZoneWC_Actual + factor * 1000 * Compartment_WaterContent[ii] * Z_profile.dz[ii] * (1 - Gravel_vol / 100)
        RootZoneWC_SAT = RootZoneWC_SAT + factor * 1000 * Z_profile.th_SAT[ii] * Z_profile.dz[ii] * (1 - Gravel_vol / 100)
        RootZoneWC_FC = RootZoneWC_FC + factor * 1000 * Z_profile.th_FC[ii] * Z_profile.dz[ii] * (1 - Gravel_vol / 100)
        WrWP = WrWP + factor * 1000 * Z_profile.th_WP[ii] * Z_profile.dz[ii] * (1 - Gravel_vol / 100)
        WrDry = WrDry + factor * 1000 * Z_profile.th_dry[ii] * Z_profile.dz[ii] * (1 - Gravel_vol / 100)
        WrAer = WrAer + factor * 1000 * (Z_profile.th_SAT[ii] - (AnaeroPoint / 100)) * Z_profile.dz[ii] * (1 - Gravel_vol / 100)
    if RootZoneWC_Actual < 0:
        RootZoneWC_Actual = 0

    TAW_Rz = max(RootZoneWC_FC - WrWP, 0)
    Dr_Rz = min(RootZoneWC_FC - RootZoneWC_Actual, TAW_Rz)

    thRZ_Act = RootZoneWC_Actual / (rootdepth * 1000)
    thRZ_S = RootZoneWC_SAT / (rootdepth * 1000)
    thRZ_FC = RootZoneWC_FC / (rootdepth * 1000)
    thRZ_WP = WrWP / (rootdepth * 1000)
    thRZ_Dry = WrDry / (rootdepth * 1000)
    thRZ_Aer = WrAer / (rootdepth * 1000)

    if rootdepth > Soil_zTop:
        ztopdepth = round(Soil_zTop, 2)
        comp_sto = np.sum(round(Z_profile.dzsum, 5) <= ztopdepth)
        RootZoneWC_Actual_Ztop = 0
        RootZoneWC_FC_Ztop = 0
        RootZoneWC_WP_Ztop = 0
        WrThresh_Zt = 0
        assert comp_sto > 0
        for ii in range(comp_sto):
            if Z_profile.dzsum[ii] <= ztopdepth:
                factor = 1
            else:
                frac_value = ztopdepth - (Z_profile.dzsum[ii] - Z_profile.dz[ii])
                if frac_value > 0:
                    factor = frac_value / Z_profile.dz[ii]
                else:
                    factor = 0

            Gravel_vol = gravel_mass_to_vol(Z_profile.th_SAT[ii], GravelMass_percent)
            RootZoneWC_Actual_Ztop = RootZoneWC_Actual_Ztop + (factor * 1000 * Compartment_WaterContent[ii] * Z_profile.dz[ii] * (1 - Gravel_vol / 100))
            RootZoneWC_FC_Ztop = RootZoneWC_FC_Ztop + (factor * 1000 * Z_profile.th_FC[ii] * Z_profile.dz[ii] * (1 - Gravel_vol / 100))
            RootZoneWC_WP_Ztop = RootZoneWC_WP_Ztop + (factor * 1000 * Z_profile.th_WP[ii] * Z_profile.dz[ii] * (1 - Gravel_vol / 100))
            WrThresh_Zt = WrThresh_Zt + (
                factor * 1000 * Z_profile.th_WP[ii] * Z_profile.dz[ii] * (1 - Gravel_vol / 100)
            )

        if RootZoneWC_Actual_Ztop < 0:
            RootZoneWC_Actual_Ztop = 0

        TAW_Zt = max(RootZoneWC_FC_Ztop - RootZoneWC_WP_Ztop, 0)
        Dr_Zt = min(RootZoneWC_FC_Ztop - RootZoneWC_Actual_Ztop, TAW_Zt)
    else:
        Dr_Zt = Dr_Rz
        TAW_Zt = TAW_Rz
        RootZoneWC_Actual_Ztop = RootZoneWC_Actual
        RootZoneWC_FC_Ztop = RootZoneWC_FC
        RootZoneWC_WP_Ztop = WrWP

    return (
        RootZoneWC_Actual,
        Dr_Zt,
        Dr_Rz,
        TAW_Zt,
        TAW_Rz,
        thRZ_Act,
        thRZ_S,
        thRZ_FC,
        thRZ_WP,
        thRZ_Dry,
        thRZ_Aer,
        RootZoneWC_FC,
        WrWP,
        RootZoneWC_Actual_Ztop,
        RootZoneWC_FC_Ztop,
        RootZoneWC_WP_Ztop,
    )


def growth_stage(tadj, GDD_Canopy10pct, GDDays_ToMaxCanopy, GDDays_ToSenescence):
    if tadj <= GDD_Canopy10pct:
        stage = 1
    elif tadj <= GDDays_ToMaxCanopy:
        stage = 2
    elif tadj <= GDDays_ToSenescence:
        stage = 3
    elif tadj > GDDays_ToSenescence:
        stage = 4
    return stage


def cc_development_growth(CCo, CCx, CGC, dt):
    CCiActual = CCo * np.exp(CGC * dt)
    if CCiActual > CCx / 2:
        CCiActual = CCx - 0.25 * (CCx / CCo) * CCx * np.exp(-CGC * dt)
    if CCiActual > CCx:
        CCiActual = CCx
    if CCiActual > 1:
        CCiActual = 1
    elif CCiActual < 0:
        CCiActual = 0
    return CCiActual


def cc_development_decline(CCx, CCo, CDC, CGC, dt, GDDays_ToSenescence, GDDays_ToEmergence):
    if CCx < 0.001:
        CCiActual = 0
    else:
        CCx_Adjusted_temp = cc_development_growth(CCo, CCx, CGC, GDDays_ToSenescence - GDDays_ToEmergence)
        GDDCDC_adj = CDC * (CCx_Adjusted_temp + 2.29) / (CCx + 2.29)
        if CCx_Adjusted_temp < 0.001:
            CCiActual = 0
        else:
            CCiActual = CCx_Adjusted_temp * (1 - 0.05 * (np.exp((dt - GDDays_ToSenescence) * 3.33 * GDDCDC_adj / (CCx_Adjusted_temp + 2.29)) - 1))
    if CCiActual > 1:
        CCiActual = 1
    elif CCiActual < 0:
        CCiActual = 0
    return CCiActual


def cc_required_time(cc_prev, CCo, CCx, CGC, CDC, Mode):
    if Mode == "CGC":
        if cc_prev <= (CCx / 2):
            CGCx = np.log(cc_prev / CCo)
        else:
            CGCx = np.log((0.25 * CCx * CCx / CCo) / (CCx - cc_prev))
        tReq = CGCx / CGC
    elif Mode == "CDC":
        tReq = (np.log(1 + (1 - cc_prev / CCx) / 0.05)) / (CDC / CCx)
    return tReq


def adjust_CCx(cc_prev, CCo, CCx, CGC, CDC, dt, tSum, DevEnd, CCx0):
    tCCtmp = cc_required_time(cc_prev, CCo, CCx, CGC, CDC, "CGC")
    if tCCtmp > 0:
        tCCtmp = tCCtmp + (DevEnd - tSum) + dt
        CCx_Adjusted_temp = cc_development_growth(CCo, CCx, CGC, tCCtmp)
    else:
        CCx_Adjusted_temp = 0
    return CCx_Adjusted_temp


def update_CCx_CDC(cc_prev, CDC, CCx, dt):
    CCx_Adjusted_temp = cc_prev / (1 - 0.05 * (np.exp(dt * ((CDC * 3.33) / (CCx + 2.29))) - 1))
    CDCadj = CDC * ((CCx_Adjusted_temp + 2.29) / (CCx + 2.29))
    return CCx_Adjusted_temp, CDCadj


def length_canopy_decline(CCx, CDC, epsilon_0=2.22e-16):
    ND = 0
    if CCx > 0:
        if CDC <= epsilon_0:
            ND = 0
        else:
            ND = roundc_int32(((CCx + 2.29) / (CDC * 3.33)) * np.log(1 + 1 / 0.05) + 0.50)
    return ND


def evap_layer_wc(Compartment_WaterContent, EvapZ, Z_profile):
    comp_sto = np.sum(Z_profile.dzsum < EvapZ) + 1
    Wevap_SAT = 0
    Wevap_FC = 0
    Wevap_WP = 0
    Wevap_Dry = 0
    Wevap_Act = 0
    for ii in range(int(comp_sto)):
        if Z_profile.dzsum[ii] > EvapZ:
            factor = 1 - ((Z_profile.dzsum[ii] - EvapZ) / Z_profile.dz[ii])
        else:
            factor = 1
        Wevap_Act += factor * 1000 * Compartment_WaterContent[ii] * Z_profile.dz[ii]
        Wevap_SAT += factor * 1000 * Z_profile.th_SAT[ii] * Z_profile.dz[ii]
        Wevap_FC += factor * 1000 * Z_profile.th_FC[ii] * Z_profile.dz[ii]
        Wevap_WP += factor * 1000 * Z_profile.th_WP[ii] * Z_profile.dz[ii]
        Wevap_Dry += factor * 1000 * Z_profile.th_dry[ii] * Z_profile.dz[ii]
    if Wevap_Act < 0:
        Wevap_Act = 0
    return (Wevap_SAT, Wevap_FC, Wevap_WP, Wevap_Dry, Wevap_Act)


def soil_evaporation_reduction_coefficient(Wrel, Edecline):
    if Wrel <= 0.00001:
        Kr = 0
    else:
        if Wrel >= 0.99999:
            Kr = 1
        else:
            Kr = (np.exp(Edecline * Wrel) - 1) / (np.exp(Edecline) - 1)
    return Kr


def calculate_ks_cold(T0, T1, Tin):
    Mo = 0.02
    Mx = 1
    Trel = (Tin - T0) / (T1 - T0)
    MRate = (-1) * (np.log((Mo * Mx - (1 - Mo) * Mo) / ((1 - Mo) * (Mx - Mo))))
    Ksi = (Mo * Mx) / (Mo + (Mx - Mo) * np.exp(-MRate * Trel))
    Ksi = Ksi - Mo * (1 - Trel)
    return Ksi


def aeration_stress(aer_days, LagAer, thRZ_Act, thRZ_Aer, thRZ_S):
    Ksa_Aer = 1
    if thRZ_Act > thRZ_Aer:
        aer_days = aer_days + 1
        if thRZ_Act > thRZ_S:
            thRZ_Act = thRZ_S
        if aer_days > LagAer:
            aer_days = LagAer
        Ksa_Aer = 1 - (1 - ((thRZ_S - thRZ_Act) / (thRZ_S - thRZ_Aer))) * (aer_days * 1 / LagAer)
    else:
        aer_days = 0
    return (Ksa_Aer, aer_days)


def calculate_dap(DAP, GDD_given, GDD_daily, GDD, DelayedDays):
    if DelayedDays == 0:
        GDD_given = GDD_given
    else:
        GDD_given = GDD_given - GDD[DelayedDays - 1]
    GDD_remaining = round(GDD_given)
    i = 0
    while GDD_remaining > 0:
        GDD_remaining = GDD_remaining - GDD_daily[i]
        i += 1
    return i


def first_day_exceed_threshold(cum_gdd, threshold):
    """Return 1-based first day where cum_gdd > threshold, or len(cum_gdd)+1."""
    idx = np.where(cum_gdd > threshold)[0]
    if idx.size == 0:
        return len(cum_gdd) + 1
    return int(idx[0]) + 1


def temperature_stress(T0, T1, Tin):
    M = 1
    if T0 < T1:
        a = 1
    else:
        a = -1
    if (a * Tin) > a * T0 and a * Tin < a * T1:
        M = calculate_ks_cold(T0, T1, Tin)
        if M < 0:
            M = 0
        if M > 1:
            M = 1
    else:
        if a * Tin <= a * T0:
            M = 0
        if a * Tin >= a * T1:
            M = 1
    return M


def bm_range(dHI_anthe):
    if dHI_anthe <= 0:
        BMR = 0
    else:
        BMR = np.log(dHI_anthe) / 5.62
    if BMR > 1:
        BMR = 1
    return BMR


def hiadj_pre_anthe(B, B_ns, CCiActual, dHI_anthe):
    if B_ns < 0.0001:
        Fpre = 1
    else:
        RatioBM = B / B_ns
        if RatioBM > 1:
            RatioBM = 1
        RangeBM = bm_range(dHI_anthe)
        Rini = 1 - RangeBM
        REnd = 1
        RMax = Rini + (2 / 3) * (REnd - Rini)
        if RatioBM <= Rini:
            Fpre = 1
        elif RatioBM <= RMax:
            Fpre = 1 + (1 + np.sin(np.pi * (1.5 - (RatioBM - Rini) / (RMax - Rini)))) * (dHI_anthe / 200)
        elif RatioBM <= REnd:
            Fpre = 1 + (1 + np.sin(np.pi * (0.5 + (RatioBM - RMax) / (REnd - RMax)))) * (dHI_anthe / 200)
        else:
            Fpre = 1
    if CCiActual <= 0.01:
        Fpre = 0
    return Fpre


def hiadj_pol(CCiActual, Fpol, DaysLengthFlowering, PercCCxHIfinal, fExcess, Ks_pol, Kst_PolC, Kst_PolH, HIt):
    if HIt == 0:
        FracFlow = 0
    elif HIt > 0:
        t1 = HIt - 1
        if t1 == 0:
            F1 = 0
        else:
            t1Pct = 100 * (t1 / DaysLengthFlowering)
            if t1Pct > 100:
                F1 = 1
            else:
                F1 = 0.00558 * np.exp(0.63 * np.log(t1Pct)) - (0.000969 * t1Pct) - 0.00383
                if F1 < 0:
                    F1 = 0
        t2 = HIt
        if t2 == 0:
            F2 = 0
        else:
            t2Pct = 100 * (t2 / DaysLengthFlowering)
            if t2Pct > 100:
                F2 = 1
            else:
                F2 = 0.00558 * np.exp(0.63 * np.log(t2Pct)) - (0.000969 * t2Pct) - 0.00383
                if F2 < 0:
                    F2 = 0
        if abs(F1 - F2) < 0.0000001:
            F = 0
        else:
            F = 100 * ((F1 + F2) / 2) / DaysLengthFlowering
        FracFlow = F
    if CCiActual < PercCCxHIfinal:
        dFol = 0
    else:
        Ks = min(Ks_pol, Kst_PolC, Kst_PolH)
        dFol = Ks * FracFlow * (1 + fExcess / 100)
    Fpol = Fpol + dFol
    if Fpol > 1:
        Fpol = 1
    return Fpol


def hiadj_post_anthe(
    DAP,
    DelayedDays,
    ScorAT1,
    ScorAT2,
    DaysToFlowering,
    DaysToSenescence,
    crop_determinacy,
    f_pre,
    HI_aCoeff,
    HI_bCoeff,
    CCiActual,
    Ksw_exp,
    Ksw_sto,
    fpost_upp,
    fpost_dwn,
    DaysLengthFlowering,
    DaysYieldFormation,
):
    ScorAT1_init = ScorAT1
    ScorAT2_init = ScorAT2
    if crop_determinacy == True:
        tmax1 = round(DaysLengthFlowering / 2)
    else:
        tmax1 = DaysToSenescence - DaysToFlowering
    if DAP <= (DelayedDays + 1 + DaysToFlowering + tmax1) and tmax1 > 0 and f_pre > 0.99 and CCiActual > 0.001 and HI_aCoeff > 0:
        dCor = 1 + (1 - Ksw_exp) / HI_aCoeff
        ScorAT1 = ScorAT1_init + (dCor / tmax1)
        DayCor = DAP - (DelayedDays + 1 + DaysToFlowering)
        fpost_upp = (tmax1 / DayCor) * ScorAT1
    tmax2 = DaysYieldFormation
    if DAP <= (DelayedDays + 1 + DaysToFlowering + tmax2) and tmax2 > 0 and f_pre > 0.99 and CCiActual > 0.001 and HI_bCoeff > 0:
        if Ksw_sto > 0.001:
            dCor = (Ksw_sto ** 0.1) * (1 - (1 - Ksw_sto) / HI_bCoeff)
        else:
            dCor = 0
        ScorAT2 = ScorAT2_init + dCor / tmax2
        DayCor = DAP - (DelayedDays + 1 + DaysToFlowering)
        fpost_dwn = (tmax2 / DayCor) * ScorAT2
    if tmax1 == 0 and tmax2 == 0:
        f_post = 1
    else:
        if tmax2 == 0:
            f_post = fpost_upp
        else:
            if tmax1 == 0:
                f_post = fpost_dwn
            elif tmax1 <= tmax2:
                f_post = fpost_dwn * ((tmax1 * fpost_upp + (tmax2 - tmax1)) / tmax2)
            else:
                f_post = fpost_upp * ((tmax2 * fpost_dwn + (tmax1 - tmax2)) / tmax1)
    return (ScorAT1, ScorAT2, fpost_upp, fpost_dwn, f_post)


# Backward-compatible names used by the current bridge layer.
Gravel_mass_to_vol = gravel_mass_to_vol
CC_development_growth = cc_development_growth
CC_development_decline = cc_development_decline
LengthCanopyDecline = length_canopy_decline
Evap_layer_WC = evap_layer_wc
SoilEvaporationReductionCoefficient = soil_evaporation_reduction_coefficient
Calculate_KsCold = calculate_ks_cold
calculate_DAP = calculate_dap
BMRange = bm_range
HIadj_pre_anthe = hiadj_pre_anthe
HIadj_pol = hiadj_pol
HIadj_post_anthe = hiadj_post_anthe
