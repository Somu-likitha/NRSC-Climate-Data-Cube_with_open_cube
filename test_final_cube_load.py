
import numpy as np
from datacube import Datacube
from odc.geo import GeoBox, CRS
from affine import Affine

# --------------------------------------------------
# 1. Connect to Open Data Cube
# --------------------------------------------------
dc = Datacube(
    app="scatsat_final_cube_validation",
    config=r"C:\nrsc\datacube_wind.conf"
)

# --------------------------------------------------
# 2. Define the exact source grid
# EPSG:4326 is a provisional CRS assumption.
# --------------------------------------------------
transform = Affine(
    0.25, 0.0, 0.0,
    0.0, -0.25, 89.875
)

source_grid = GeoBox(
    (719, 1440),
    transform,
    CRS("EPSG:4326")
)

# --------------------------------------------------
# 3. Define all seven measurements
# --------------------------------------------------
measurements = [
    "zonal_wind",
    "zonal_wind_error",
    "meridional_wind",
    "meridional_wind_error",
    "zonal_wind_stress",
    "meridional_wind_stress",
    "wind_stress_curl"
]

print("\n==========================================")
print("SCATSAT FOUR-DAY DATA CUBE VALIDATION")
print("==========================================")

print("\nExpected dates: 2020-10-01 to 2020-10-04")
print("Expected grid: 719 x 1440")
print("Expected measurements:", len(measurements))

all_passed = True

# --------------------------------------------------
# 4. Load and validate each measurement
# --------------------------------------------------
for measurement in measurements:

    print("\n------------------------------------------")
    print("MEASUREMENT:", measurement)
    print("------------------------------------------")

    try:
        data = dc.load(
            product="scatsat_ocean_wind_geotiff",
            time=("2020-10-01", "2020-10-05"),
            measurements=[measurement],
            like=source_grid
        )

        print("Loaded dimensions:", dict(data.sizes))

        if "time" not in data.sizes or data.sizes["time"] != 4:
            print("ERROR: Expected exactly four daily records.")
            all_passed = False
            data.close()
            continue

        variable = data[measurement]

        if variable.shape != (4, 719, 1440):
            print("ERROR: Unexpected variable shape:", variable.shape)
            all_passed = False
            data.close()
            continue

        print("Shape:", variable.shape)

        # Validate each date separately
        for index, date_value in enumerate(data.time.values):

            date_text = str(date_value)[:10]
            array = np.asarray(variable.isel(time=index).values)

            valid_mask = np.isfinite(array) & (array != -9999)
            valid_values = array[valid_mask]

            valid_count = int(valid_mask.sum())
            missing_count = int(array.size - valid_count)

            print("\nDate:", date_text)
            print("Valid cells:", valid_count)
            print("Missing cells:", missing_count)

            if valid_count > 0:
                print("Minimum:", float(valid_values.min()))
                print("Maximum:", float(valid_values.max()))
                print("Mean:", float(valid_values.mean()))
            else:
                print("ERROR: No valid data found.")
                all_passed = False

        print("\nSUCCESS: Measurement loaded:", measurement)
        data.close()

    except Exception as error:
        print("\nFAILED:", measurement)
        print("Error:", repr(error))
        all_passed = False

# --------------------------------------------------
# 5. Final result
# --------------------------------------------------
print("\n==========================================")

if all_passed:
    print("SUCCESS: FOUR-DAY DATA CUBE VALIDATION COMPLETED")
    print("All seven measurements were loaded and checked.")
else:
    print("VALIDATION INCOMPLETE")
    print("Please inspect the errors printed above.")

print("==========================================")

dc.close()
