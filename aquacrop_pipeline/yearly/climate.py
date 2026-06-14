"""Yearly climate input preparation and GDD calculation."""

import calendar

import numpy as np


def prepare_year_climate_inputs(
    *,
    year,
    planting_date,
    tmin_sum,
    tmax_sum,
    precp_sum,
    ETo_sum,
    GDDMethod,
    Tupper,
    Tbase,
    climate_start_year,
):
    """Prepare one year's climate arrays and growing degree days.

    This mirrors the original AquaCrop script's year-loop climate block.
    Temperature inputs are expected in Kelvin and converted to Celsius.
    """
    if calendar.isleap(year):
        day_num_year = 366
    else:
        day_num_year = 365

    climate_start_year = int(climate_start_year)
    year_idx = int(year) - climate_start_year
    next_year_idx = year_idx + 1
    _validate_climate_year_window(
        year=year,
        climate_start_year=climate_start_year,
        year_idx=year_idx,
        next_year_idx=next_year_idx,
        climate_arrays=(tmin_sum, tmax_sum, precp_sum, ETo_sum),
    )

    Tmin = np.round(tmin_sum[year_idx, 0:day_num_year] - 273.15, 2)
    Tmin_next_year = np.round(tmin_sum[next_year_idx, 0:365] - 273.15, 2)
    Tmin = np.append(Tmin, Tmin_next_year)

    Tmax = np.round(tmax_sum[year_idx, 0:day_num_year] - 273.15, 2)
    Tmax_next_year = np.round(tmax_sum[next_year_idx, 0:365] - 273.15, 2)
    Tmax = np.append(Tmax, Tmax_next_year)

    Precp = precp_sum[year_idx, :day_num_year]
    ETo = ETo_sum[year_idx, :day_num_year]

    T_mean = (Tmin + Tmax) / 2
    GDD_daily = np.zeros((day_num_year + 365))
    Tmax_adj = np.copy(Tmax)
    Tmin_adj = np.copy(Tmin)

    if GDDMethod == 2:
        for i in range(day_num_year + 365):
            if Tmax_adj[i] > Tupper:
                Tmax_adj[i] = Tupper
            elif Tmax_adj[i] < Tbase:
                Tmax_adj[i] = Tbase
        for i in range(0, day_num_year + 365):
            if Tmin_adj[i] > Tupper:
                Tmin_adj[i] = Tupper
            elif Tmin_adj[i] < Tbase:
                Tmin_adj[i] = Tbase
        T_average = (Tmin_adj + Tmax_adj) / 2
    if GDDMethod == 3:
        for i in range(day_num_year + 365):
            if Tmax_adj[i] > Tupper:
                Tmax_adj[i] = Tupper
            elif Tmax_adj[i] < Tbase:
                Tmax_adj[i] = Tbase
        for i in range(0, day_num_year + 365):
            if Tmin_adj[i] > Tupper:
                Tmin_adj[i] = Tupper
        T_average = (Tmin_adj + Tmax_adj) / 2

    for i in range(day_num_year + 365):
        if T_average[i] <= Tbase:
            GDD_daily[i] = 0
        else:
            GDD_daily[i] = T_average[i] - Tbase

    GDD = np.cumsum(GDD_daily[planting_date - 1 :])
    GDD_daily = GDD_daily[planting_date - 1 :]

    return {
        "day_num_year": day_num_year,
        "Tmin": Tmin,
        "Tmax": Tmax,
        "Precp": Precp,
        "ETo": ETo,
        "T_mean": T_mean,
        "GDD_daily": GDD_daily,
        "GDD": GDD,
    }


def _validate_climate_year_window(
    *,
    year,
    climate_start_year,
    year_idx,
    next_year_idx,
    climate_arrays,
):
    if year_idx < 0:
        raise ValueError(
            f"Requested simulation year {year} is before climate_start_year={climate_start_year}. "
            "Set CLIMATE_START_YEAR to the first year represented by the climate .npy arrays."
        )

    available_year_counts = [np.asarray(array).shape[0] for array in climate_arrays]
    min_available_years = min(available_year_counts)
    if next_year_idx >= min_available_years:
        last_available_year = climate_start_year + min_available_years - 1
        raise ValueError(
            f"Climate inputs are not long enough for simulation year {year}. "
            f"With climate_start_year={climate_start_year}, the shortest climate array ends at "
            f"{last_available_year}, but AquaCrop needs both {year} and {int(year) + 1}. "
            "Climate .npy files must be continuous from CLIMATE_START_YEAR through at least "
            "end_year + 1."
        )
