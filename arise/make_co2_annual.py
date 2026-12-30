import numpy as np

source_path = "INPUT/DATA/SSP2_4.5.CO2"
output_path = "INPUT/DATA/SSP2_4.5_annual.CO2"

with open(source_path) as file:
    header = file.readlines()[:3]

years, values = np.loadtxt(source_path, skiprows = 3, unpack = True)
all_years = np.arange(years[0], years[-1] + 1)
all_values = np.interp(all_years, years, values)

with open(output_path, "w") as file:
    file.writelines(header)
    for year, value in zip(all_years, all_values):
        file.write(f"{int(year)}  {value:.2f}\n")

for year in range(1980, 2069, 5):
    print(year, all_values[all_years == year][0].round(2))