"""Yearly crop calendar parameter preparation."""

import numpy as np


def prepare_year_calendar_parameters(
    *,
    GDD,
    GDDays_ToEmergence,
    GDDays_ToSenescence,
    GDDays_ToMaturity,
    GDDays_ToFlowering,
    GDDLengthFlowering,
    GDDays_YieldFormation,
    crop_determinacy,
    CropType,
    DaysYieldFormation_default,
    CCo,
    CCx,
    CGC,
    first_day_exceed_threshold,
):
    """Prepare GDD-derived calendar parameters for one simulation year."""
    gdd_len = len(GDD)
    cd_sentinel = gdd_len + 1
    DaysToEmergence = first_day_exceed_threshold(GDD, GDDays_ToEmergence)
    DaysToSenescence = first_day_exceed_threshold(GDD, GDDays_ToSenescence)

    GDD_Canopy10pct = round(GDDays_ToEmergence + np.log(0.1 / CCo) / CGC)
    GDDays_ToMaxCanopy = round(GDDays_ToEmergence + (np.log((0.25 * CCx * CCx / CCo) / (CCx - (0.98 * CCx))) / CGC))
    DaysToMaxCanopy = first_day_exceed_threshold(GDD, GDDays_ToMaxCanopy)
    DaysToMaturity = first_day_exceed_threshold(GDD, GDDays_ToMaturity)
    DaysToFlowering = first_day_exceed_threshold(GDD, GDDays_ToFlowering)

    if crop_determinacy == 1:
        GDDays_FinalCCx = round(GDDays_ToFlowering + GDDLengthFlowering / 2)
    else:
        GDDays_FinalCCx = GDDays_ToSenescence
    if GDDays_FinalCCx > GDDays_ToSenescence:
        GDDays_FinalCCx = GDDays_ToSenescence
    DaysFinalCCx = first_day_exceed_threshold(GDD, GDDays_FinalCCx)

    GDDays_ToHIo = GDDays_ToFlowering + GDDays_YieldFormation
    DaysToHIo = first_day_exceed_threshold(GDD, GDDays_ToHIo)

    GDDays_ToFloweringEnd = None
    DaysToFloweringEnd = None
    if DaysToFlowering > gdd_len:
        DaysYieldFormation = DaysYieldFormation_default
        DaysToFloweringEnd = cd_sentinel
        DaysLengthFlowering = 0
    else:
        flower_start_gdd = GDD[DaysToFlowering - 1]
        yform_idx = np.where((GDD - flower_start_gdd) >= GDDays_YieldFormation)[0]
        if yform_idx.size == 0:
            remaining_window = max(gdd_len - DaysToFlowering + 1, 0)
            DaysYieldFormation = max(remaining_window, DaysYieldFormation_default)
        else:
            DaysYieldFormation = int(yform_idx[0]) + 1 - DaysToFlowering

        if CropType == 2:
            GDDays_ToFloweringEnd = flower_start_gdd + GDDLengthFlowering
            flw_end_idx = np.where(GDDays_ToFloweringEnd <= GDD)[0]
            if flw_end_idx.size == 0:
                DaysToFloweringEnd = cd_sentinel
                DaysLengthFlowering = 0
            else:
                DaysToFloweringEnd = int(flw_end_idx[0]) + 1
                DaysLengthFlowering = max(DaysToFloweringEnd - DaysToFlowering, 0)

    return {
        "gdd_len": gdd_len,
        "cd_sentinel": cd_sentinel,
        "DaysToEmergence": DaysToEmergence,
        "DaysToSenescence": DaysToSenescence,
        "GDD_Canopy10pct": GDD_Canopy10pct,
        "GDDays_ToMaxCanopy": GDDays_ToMaxCanopy,
        "DaysToMaxCanopy": DaysToMaxCanopy,
        "DaysToMaturity": DaysToMaturity,
        "DaysToFlowering": DaysToFlowering,
        "GDDays_FinalCCx": GDDays_FinalCCx,
        "DaysFinalCCx": DaysFinalCCx,
        "GDDays_ToHIo": GDDays_ToHIo,
        "DaysToHIo": DaysToHIo,
        "DaysYieldFormation": DaysYieldFormation,
        "GDDays_ToFloweringEnd": GDDays_ToFloweringEnd,
        "DaysToFloweringEnd": DaysToFloweringEnd,
        "DaysLengthFlowering": DaysLengthFlowering,
    }
