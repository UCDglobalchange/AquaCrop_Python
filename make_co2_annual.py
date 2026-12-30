import numpy as np

# The SSP files only have one value per decade after 2021, and AquaCrop needs one per year
for scenario in ("SSP2_4.5", "SSP5_8.5"):
    source_path = f"INPUT/DATA/{scenario}.CO2"
    output_path = f"INPUT/DATA/{scenario}_annual.CO2"

    with open(source_path) as file:
        header = file.readlines()[:3]

    years, values = np.loadtxt(source_path, skiprows = 3, unpack = True)
    all_years = np.arange(years[0], years[-1] + 1)
    all_values = np.interp(all_years, years, values)

    with open(output_path, "w") as file:
        file.writelines(header)
        for year, value in zip(all_years, all_values):
            file.write(f"{int(year)}  {value:.2f}\n")

    print(output_path, "done")
