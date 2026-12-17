
from pathlib import Path
import xarray as xr
import numpy as np

ROOT = Path(r"C:\nrsc")

files = sorted(ROOT.glob("**/*.nc"))

expected_variables = [
    "zonal_wind",
    "zonal_wind_error",
    "meridional_wind",
    "meridional_wind_error",
    "zonal_wind_stress",
    "meridional_wind_stress",
    "wind_stress_curl",
]

reference_lat = None
reference_lon = None
reference_variables = None

print("=" * 85)
print("SCATSAT FOUR-DAY DATA VALIDATION REPORT")
print("=" * 85)

if len(files) != 4:
    print("WARNING: Expected 4 files, found:", len(files))

for file in files:

    print("\n" + "=" * 85)
    print("FILE:", file.name)

    try:
        # Decode fill values and scale factors, but leave time undecoded.
        with xr.open_dataset(
            file,
            decode_times=False,
            mask_and_scale=True
        ) as ds:

            print("Product date:", ds.attrs.get("Product Date"))
            print("Dimensions:", dict(ds.sizes))

            lat = ds["latitude"].values
            lon = ds["longitude"].values
            variables = set(ds.data_vars)

            print("\nGRID VALIDATION")

            if reference_lat is None:
                reference_lat = lat.copy()
                reference_lon = lon.copy()
                reference_variables = variables.copy()
                print("Reference grid established.")
            else:
                print(
                    "Latitude grid matches:",
                    np.array_equal(reference_lat, lat)
                )
                print(
                    "Longitude grid matches:",
                    np.array_equal(reference_lon, lon)
                )
                print(
                    "Variable names match:",
                    reference_variables == variables
                )

            print("Latitude spacing:", np.unique(np.diff(lat)))
            print("Longitude spacing:", np.unique(np.diff(lon)))

            print("\nMEASUREMENT VALIDATION")

            for name in expected_variables:

                if name not in ds:
                    print(name, ": MISSING")
                    continue

                var = ds[name]
                values = np.asarray(var.values, dtype=np.float64)

                valid = np.isfinite(values)

                # The NetCDF reader should mask the declared fill value.
                valid_count = int(valid.sum())
                total_count = int(values.size)
                missing_count = total_count - valid_count

                print("\nVariable:", name)
                print("Units:", var.attrs.get("units", "Not specified"))
                print("Total cells:", total_count)
                print("Valid cells:", valid_count)
                print("Missing/non-finite cells:", missing_count)
                print(
                    "Valid percentage:",
                    round(100 * valid_count / total_count, 3)
                )

                if valid_count:
                    valid_values = values[valid]

                    print("Minimum:", float(valid_values.min()))
                    print("Maximum:", float(valid_values.max()))
                    print("Mean:", float(valid_values.mean()))

                if name in [
                    "zonal_wind_error",
                    "meridional_wind_error"
                ]:
                    acceptable = valid & (values <= 0.3)
                    print(
                        "Error values <= 0.3:",
                        int(acceptable.sum())
                    )

            print("\nTIME COORDINATE")
            print("Day value:", ds["day"].values)
            print("Day attributes:", ds["day"].attrs)

    except Exception as exc:
        print("VALIDATION ERROR:", repr(exc))

print("\n" + "=" * 85)
print("VALIDATION REPORT COMPLETED")
print("=" * 85)
