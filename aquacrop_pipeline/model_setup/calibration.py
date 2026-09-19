"""Calibration vector mapping for AquaCrop model setup."""


CALIBRATED_CROP_PARAMETER_NAMES = [
    "GDDays_ToSenescence",
    "GDDays_ToMaturity",
    "GDDays_ToFlowering",
    "GDDays_YieldFormation",
    "Tbase",
    "PlantingDens",
    "CCx",
    "CGC",
    "CDC",
    "RootMax",
    "SmaxBotQuarter",
    "KcTop",
    "WP",
    "WPy",
    "HIo",
    "GDtranspLow",
    "P_up_Senescence",
    "CropTheat",
    "PollinationTempRange",
]


def prepare_calibrated_crop_parameters(calibration_x, cal_specs, crop_para, *, calibration_source=None):
    """Map calibration vector and fixed crop-file values to model setup parameters."""
    xv = [float(v) for v in calibration_x]
    if len(xv) != len(cal_specs):
        message = f"calibration_x length {len(xv)} != expected {len(cal_specs)}"
        if calibration_source is not None:
            message = f"{message} (order from {calibration_source})"
        raise ValueError(message)

    cal = {cal_specs[i]["par"]: xv[i] for i in range(len(cal_specs))}
    result = {name: float(cal[name]) for name in CALIBRATED_CROP_PARAMETER_NAMES}

    result["GDDays_ToEmergence"] = crop_para[67]
    result["GDDLengthFlowering"] = crop_para[72]
    result["Tupper"] = crop_para[7]
    result["CropTcold"] = crop_para[25]
    result["P_low_Expansion"] = crop_para[10]
    result["P_up_Expansion_delta"] = crop_para[9] / max(result["P_low_Expansion"], 1e-12)
    result["P_up_Expansion"] = result["P_up_Expansion_delta"] * result["P_low_Expansion"]
    result["KsShapeFactor_Expansion"] = crop_para[11]
    result["P_up_stomata"] = crop_para[12]
    result["KsShapeFactor_Stomata"] = crop_para[13]
    result["KsShapeFactor_Senescence"] = crop_para[15]
    result["P_up_Pollination"] = crop_para[17]
    result["CCEffectEvapLate"] = crop_para[40]
    result["GDDays_ToMaxRooting"] = crop_para[68]

    if result["GDDays_ToSenescence"] > result["GDDays_ToMaturity"]:
        result["GDDays_ToSenescence"] = result["GDDays_ToMaturity"]
    if result["GDDays_ToMaxRooting"] > result["GDDays_ToMaturity"]:
        result["GDDays_ToMaxRooting"] = result["GDDays_ToMaturity"]

    return result
