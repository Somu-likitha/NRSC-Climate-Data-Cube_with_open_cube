
from pathlib import Path
import xarray as xr
import numpy as np

ROOT = Path(r"C:\nrsc")

for file in sorted(ROOT.glob("**/*.nc")):

    print("\n" + "=" * 80)
    print("FILE:", file.name)
    print("=" * 80)

    with xr.open_dataset(
        file,
        decode_times=False,
        mask_and_scale=False
    ) as ds:

        print("\nGLOBAL ATTRIBUTES")
        for key, value in ds.attrs.items():
            print(f"{key}: {value}")

        print("\nCOORDINATE DETAILS")
        for name, coord in ds.coords.items():
            values = np.asarray(coord.values)

            print("\nName:", name)
            print("Dimensions:", coord.dims)
            print("Shape:", coord.shape)
            print("Attributes:", coord.attrs)

            if values.size:
                print("Minimum:", values.min())
                print("Maximum:", values.max())

                if values.ndim == 1 and values.size > 1:
                    differences = np.diff(values.astype(float))
                    print("First spacing:", differences[0])
                    print("Last spacing:", differences[-1])

        print("\nDATA VARIABLE DETAILS")
        for name, var in ds.data_vars.items():
            print("\nName:", name)
            print("Dimensions:", var.dims)
            print("Shape:", var.shape)
            print("Data type:", var.dtype)
            print("Attributes:", var.attrs)
            print("Encoding:", var.encoding)

        if "day" in ds:
            print("\nRAW DAY VALUE:", ds["day"].values)
            print("DAY ATTRIBUTES:", ds["day"].attrs)

print("\nDETAIL INSPECTION COMPLETED")
