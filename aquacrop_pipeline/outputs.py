"""Output helpers for AquaCrop simulation results."""

import pandas as pd


def build_final_yield_dataframe(location_index, years, yearly_yield):
    """Build the standard Final_yield.csv table."""
    return pd.DataFrame(
        {
            "location_index": [str(location_index)] * len(years),
            "year": list(years),
            "yield": list(yearly_yield),
        }
    )


def write_final_yield_csv(location_index, years, yearly_yield, output_csv):
    """Write Final_yield.csv with columns: location_index, year, yield."""
    df = build_final_yield_dataframe(location_index, years, yearly_yield)
    df.to_csv(output_csv, index=False)
    return df
