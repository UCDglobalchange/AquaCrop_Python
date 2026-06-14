"""Yearly growth, CO2, biomass, and harvest-index parameters."""

import numpy as np


def calculate_higc(Yield_form_length, crop_HIo, HIini):
    """Calculate harvest index growth coefficient."""
    tHI = Yield_form_length
    HIGC = 0.001
    HIest = 0
    while HIest <= (0.98 * crop_HIo):
        HIGC = HIGC + 0.001
        HIest = (HIini * crop_HIo) / (HIini + (crop_HIo - HIini) * np.exp(-HIGC * tHI))
    if HIest >= crop_HIo:
        HIGC = HIGC - 0.001
    crop_HIGC = HIGC
    return crop_HIGC


def calculate_hi_linear(Yield_form_length, HIini, crop_HIo, HIGC):
    """Calculate linear harvest-index switch timing and slope."""
    ti = 0
    tmax = Yield_form_length
    HItest = 0
    HIprev = HIini
    while (HItest <= crop_HIo) and (ti < tmax):
        ti = ti + 1
        HInew = (HIini * crop_HIo) / (HIini + (crop_HIo - HIini) * np.exp(-HIGC * ti))
        HItest = HInew + (tmax - ti) * (HInew - HIprev)
        HIprev = HInew
    tSwitch = ti - 1
    if tSwitch > 0:
        HIest = (HIini * crop_HIo) / (HIini + (crop_HIo - HIini) * np.exp(-HIGC * tSwitch))
    else:
        HIest = 0
    dHILin = (crop_HIo - HIest) / (tmax - tSwitch)
    crop_tLinSwitch = tSwitch
    crop_dHILinear = dHILin
    return crop_tLinSwitch, crop_dHILinear


def prepare_year_growth_parameters(
    *,
    DaysYieldFormation,
    HIo,
    WP,
    WPy,
    CO2i,
    crop_para,
    CO2Ref=369.41,
):
    """Prepare yearly growth and harvest-index parameters."""
    PercCCxHIfinal = 0.05
    HI_final = HIo
    HIini = 0.01
    HIref = 0

    HIGC = calculate_higc(DaysYieldFormation, HIo, HIini)
    tLinSwitch, dHILinear = calculate_hi_linear(DaysYieldFormation, HIini, HIo, HIGC)

    fsink = crop_para[61] / 100
    bSted = 0.000138
    bFace = 0.001165
    if WP >= 40:
        ftype = 0
    elif WP <= 20:
        ftype = 1
    else:
        ftype = (40 - WP) / (40 - 20)

    fCO2Old = None
    fCO2adj = None
    if CO2i <= 550:
        if CO2i <= CO2Ref:
            w_CO2 = 0
        else:
            w_CO2 = 1 - (550 - CO2i) / (550 - CO2Ref)
        fCO2Old = (CO2i / CO2Ref) / (
            1
            + (CO2i - CO2Ref)
            * ((1 - w_CO2) * bSted + w_CO2 * (fsink * bSted + (1 - fsink) * bFace))
        )

    if CO2i > CO2Ref:
        fShape = -4.61824 - 3.43831 * fsink - 5.32587 * fsink * fsink
        if CO2i >= 2000:
            fCO2adj = 1.58
        else:
            CO2rel = (CO2i - CO2Ref) / (2000 - CO2Ref)
            fCO2adj = 1 + 0.58 * ((np.exp(CO2rel * fShape) - 1) / (np.exp(fShape) - 1))

    if CO2i <= CO2Ref:
        fCO2 = fCO2Old
    elif CO2i > 550:
        fCO2 = fCO2adj
    elif CO2i <= 550:
        fCO2 = fCO2adj
        if fCO2Old < fCO2adj:
            fCO2 = fCO2Old
    if fCO2 > 1.58:
        fCO2 = 1.58

    return {
        "CO2Ref": CO2Ref,
        "PercCCxHIfinal": PercCCxHIfinal,
        "HI_final": HI_final,
        "HIini": HIini,
        "HIref": HIref,
        "HIGC": HIGC,
        "tLinSwitch": tLinSwitch,
        "dHILinear": dHILinear,
        "fsink": fsink,
        "bSted": bSted,
        "bFace": bFace,
        "ftype": ftype,
        "fCO2": fCO2,
        "dHI_anthe": crop_para[63],
        "fExcess": crop_para[57],
        "f_pol": 0,
        "HI_aCoeff": crop_para[64],
        "HI_bCoeff": crop_para[65],
        "DHImax": crop_para[66],
        "WPy": WPy,
    }
