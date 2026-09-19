"""Crop parameter preparation for simulation runs."""


def _cap_growth_durations(parameters):
    if (
        "GDDays_ToSenescence" in parameters
        and "GDDays_ToMaturity" in parameters
        and parameters["GDDays_ToSenescence"] > parameters["GDDays_ToMaturity"]
    ):
        parameters["GDDays_ToSenescence"] = parameters["GDDays_ToMaturity"]
    if (
        "GDDays_ToMaxRooting" in parameters
        and "GDDays_ToMaturity" in parameters
        and parameters["GDDays_ToMaxRooting"] > parameters["GDDays_ToMaturity"]
    ):
        parameters["GDDays_ToMaxRooting"] = parameters["GDDays_ToMaturity"]
    return parameters


def prepare_crop_parameters_from_cro(crop_para):
    """Prepare AquaCrop simulation parameters from the official CRO parameter array."""
    parameters = {
        "Tbase": crop_para[6],
        "Tupper": crop_para[7],
        "P_up_Expansion": crop_para[9],
        "P_low_Expansion": crop_para[10],
        "KsShapeFactor_Expansion": crop_para[11],
        "P_up_stomata": crop_para[12],
        "KsShapeFactor_Stomata": crop_para[13],
        "P_up_Senescence": crop_para[14],
        "KsShapeFactor_Senescence": crop_para[15],
        "P_up_Pollination": crop_para[17],
        "CropTcold": crop_para[25],
        "CropTheat": crop_para[26],
        "GDtranspLow": crop_para[27],
        "KcTop": crop_para[33],
        "RootMax": crop_para[36],
        "SmaxBotQuarter": crop_para[39],
        "CCEffectEvapLate": crop_para[40],
        "PlantingDens": crop_para[43],
        "CCx": crop_para[48],
        "WP": crop_para[59],
        "WPy": crop_para[60],
        "HIo": crop_para[62] / 100,
        "GDDays_ToEmergence": crop_para[67],
        "GDDays_ToMaxRooting": crop_para[68],
        "GDDays_ToSenescence": crop_para[69],
        "GDDays_ToMaturity": crop_para[70],
        "GDDays_ToFlowering": crop_para[71],
        "GDDLengthFlowering": crop_para[72],
        "CGC": crop_para[73],
        "CDC": crop_para[74],
        "GDDays_YieldFormation": crop_para[75],
        "PollinationTempRange": 5,
    }
    parameters["P_up_Expansion_delta"] = parameters["P_up_Expansion"] / max(parameters["P_low_Expansion"], 1e-12)
    return _cap_growth_durations(parameters)


def apply_customized_crop_parameters(parameters, customized_parameters=None):
    """Return a copy of crop parameters with explicit user customizations applied."""
    result = dict(parameters)
    if customized_parameters is None:
        return result

    for name, value in customized_parameters.items():
        if name not in result:
            raise KeyError(f"Unknown customized crop parameter: {name}")
        result[name] = float(value)

    if "P_up_Expansion" in customized_parameters or "P_low_Expansion" in customized_parameters:
        result["P_up_Expansion_delta"] = result["P_up_Expansion"] / max(result["P_low_Expansion"], 1e-12)

    return _cap_growth_durations(result)


def prepare_simulation_crop_parameters(crop_para, customized_parameters=None):
    """Prepare crop parameters for normal AquaCrop simulation mode."""
    parameters = prepare_crop_parameters_from_cro(crop_para)
    return apply_customized_crop_parameters(parameters, customized_parameters)
