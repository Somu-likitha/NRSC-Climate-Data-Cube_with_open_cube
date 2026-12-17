
from pathlib import Path
import xarray as xr
import numpy as np

ROOT = Path(r"C:\nrsc")

files = sorted(ROOT.glob("**/*.nc"))

print("=" * 75)
print("SCATSAT NETCDF DATASET INSPECTION")
print("=" * 75)

if not files:
    print("ERROR: No NetCDF files found in", ROOT)
    raise SystemExit(1)

print(f"\nFiles found: {len(files)}")

for file in files:
    print("\n" + "=" * 75)
    print("FILE:", file)
    print("SIZE (MB):", round(file.stat().st_size / (1024 * 1024), 2))

    try:
        with xr.open_dataset(file, decode_times=False) as ds:

            print("\n--- DIMENSIONS ---")
            print(ds.sizes)

            print("\n--- COORDINATES ---")
            for name, coord in ds.coords.items():
                print(
                    name,
                    "dimensions =", coord.dims,
                    "shape =", coord.shape,
                    "attributes =", coord.attrs
                )

            print("\n--- GLOBAL ATTRIBUTES ---")
            for key, value in ds.attrs.items():
                print(f"{key}: {value}")

            print("\n--- DATA VARIABLES ---")
            for name, var in ds.data_vars.items():

                print("\nVariable:", name)
                print("Dimensions:", var.dims)
                print("Shape:", var.shape)
                print("Data type:", var.dtype)
                print("Attributes:", var.attrs)

                if np.issubdtype(var.dtype, np.number):
                    values = np.asarray(var.values)
                    valid = values[np.isfinite(values)]

                    print("Total values:", values.size)
                    print("Valid values:", valid.size)
                    print("Missing/non-finite:", values.size - valid.size)

                    if valid.size:
                        print("Minimum:", float(valid.min()))
                        print("Maximum:", float(valid.max()))
                        print("Mean:", float(valid.mean()))

            print("\n--- DATASET SUMMARY ---")
            print(ds)

    except Exception as e:
        print("ERROR READING FILE:", repr(e))

print("\n" + "=" * 75)
print("INSPECTION FINISHED")
print("=" * 75)
