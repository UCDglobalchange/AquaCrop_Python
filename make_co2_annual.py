import numpy as np
source_path = "INPUT/DATA/SSP5_8.5.CO2"
destination_path = "INPUT/DATA/SSP5_8.5.CO2"

with open(source_path) as file:
    lines = file.readlines()

header = lines[:3]
years = []
values = []
for line in lines[3:]:
    parts = line.split()
    if len(parts) == 2:
        years.append(int(float(parts[0])))
        values.append(float(parts[1]))

years = np.array(years)
values = np.array(values)
all_years = np.arange(years.min(), years.max() + 1)
all_values = np.interp(all_years, years, values)

with open(destination_path, "w") as file:
    file.writelines(header)
    for year, val in zip(all_years, all_values):
        file.write(f"{year}  {val:.2f}\n")

print("Done")