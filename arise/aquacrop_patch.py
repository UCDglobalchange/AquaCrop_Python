'''Additions to original AquaCrop to get extra outputs'''
import numpy as np
from aquacrop_pipeline import simulation_model
from aquacrop_pipeline.daily import finalize_day, step17_harvest_index

####################
# SEASON VALUES
####################
season_totals = [] #Gives us one row per year that is simulated 

original_final_day = finalize_day.run
original_harvest_index = step17_harvest_index.run
today = {"pollination" : 0.0}

def harvest_index_and_save(state, context, *others):
    result = original_harvest_index(state, context, *others)
    today["pollination"] = float(state.values["f_pol"])
    return result

def finalize_and_save(state, context, outputs):
    result = original_final_day(state, context, outputs)
    values = state.values

    if context.values["day"] == 1:
        season_totals.append({"season_days": 0, 
                              "biomass": 0.0, 
                              "harvest_index": 0.0, 
                              "max_canopy": 0.0,
                              "canopy_at_harvest": 0.0, 
                              "pollination": 0.0, 
                              "transpiration_ratio": 0.0,
                              "transpiration": 0.0, 
                              "soil_evaporation": 0.0, 
                              "irrigation": 0.0})

        if values["growing_season"]:
            season = season_totals[-1]
            season["season_days"] += 1

            #Daily vals added up over the growing season
            season["transpiration"] += float(values["Tr"])
            season["soil_evaporation"] += float(values["EAct"])
            season["transpiration_ratio"] += float(values["Tr_ratio"])

            #Keep running total values 
            season["biomass"] = float(values["B"]) / 100 #Convert to t/ha
            season["harvest_index"] = float(values["harvest_index_adj"])
            season["irrigation"] = float(values["IrrTot"])
            season["pollination"] = today["pollination"]
            season["max_canopy"] = max(season["max_canopy"], float(values["CCiActual"]))
            season["canopy_at_harvest"] = 0.0 if values["crop_mature"] else float(values["CCiActual"])

        return result

step17_harvest_index.run = harvest_index_and_save
finalize_day.run = finalize_and_save