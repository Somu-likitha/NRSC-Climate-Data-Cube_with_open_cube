
import os
import numpy as np
import xarray as xr

ROOT = r"C:\nrsc"

FILES = [
    os.path.join(ROOT, "nices_swsw25_20201001", "S1L2WSC20201001_25.nc"),
    os.path.join(ROOT, "nices_swsw25_20201002", "S1L2WSC20201002_25.nc"),
    os.path.join(ROOT, "nices_swsw25_20201003", "S1L2WSC20201003_25.nc"),
    os.path.join(ROOT, "nices_swsw25_20201004", "S1L2WSC20201004_25.nc"),
]

ERROR_VARIABLES = ["zonal_wind_error", "meridional_wind_error"]

print("=" * 80)
print("SCATSAT DATA QUALITY INVESTIGATION")
print("=" * 80)

for file in FILES:
    print("\n" + "=" * 80)
    print("FILE:", os.path.basename(file))
    print("=" * 80)

    # Read original stored values without applying scale/offset.
    raw = xr.open_dataset(
        file, decode_times=False, mask_and_scale=False
    )

    # Read decoded values with fill values and scale factors handled.
    ds = xr.open_dataset(
        file, decode_times=False, mask_and_scale=True
    )

    print("\n1. ERROR VARIABLE INVESTIGATION")

    for var in ERROR_VARIABLES:
        raw_values = np.asarray(raw[var].values, dtype=np.float64)
        decoded_values = np.asarray(ds[var].values, dtype=np.float64)

        fill_value = raw[var].attrs.get("_FillValue")

        if fill_value is not None:
            raw_values[raw_values == fill_value] = np.nan

        raw_valid = raw_values[np.isfinite(raw_values)]
        decoded_valid = decoded_values[np.isfinite(decoded_values)]

        print(f"\n{var}")
        print("Attributes:", raw[var].attrs)
        print("Original valid count:", raw_valid.size)
        print("Original unique values (first 20):",
              np.unique(raw_valid)[:20])
        print("Original min/max:",
              np.nanmin(raw_valid), np.nanmax(raw_valid))
        print("Decoded min/max:",
              np.nanmin(decoded_valid), np.nanmax(decoded_valid))
        print("Decoded mean:", np.nanmean(decoded_valid))
        print("Decoded values <= 0.3:",
              np.sum(decoded_valid <= 0.3))

    print("\n2. EXTREME OBSERVATION LOCATIONS")

    for var in ["zonal_wind", "zonal_wind_stress"]:
        values = np.asarray(ds[var].values).squeeze()
        flat = values.ravel()

        valid_indices = np.flatnonzero(np.isfinite(flat))
        if valid_indices.size == 0:
            print(f"\nNo valid data for {var}")
            continue

        # Locate the five lowest valid observations.
        order = np.argsort(flat[valid_indices])
        selected = valid_indices[order[:5]]

        print(f"\nFive lowest values for {var}:")

        for index in selected:
            row, col = np.unravel_index(index, values.shape)

            lat = float(ds["latitude"].values[row])
            lon = float(ds["longitude"].values[col])

            u = float(ds["zonal_wind"].values.squeeze()[row, col])
            v = float(ds["meridional_wind"].values.squeeze()[row, col])
            speed = np.sqrt(u**2 + v**2)

            us = float(ds["zonal_wind_stress"].values.squeeze()[row, col])
            vs = float(ds["meridional_wind_stress"].values.squeeze()[row, col])

            print(
                f"Value={flat[index]:.8g}, "
                f"Latitude={lat:.4f}, Longitude={lon:.4f}, "
                f"U={u:.6f}, V={v:.6f}, "
                f"Wind speed={speed:.6f}, "
                f"U-stress={us:.6f}, V-stress={vs:.6f}"
            )

    raw.close()
    ds.close()

print("\n" + "=" * 80)
print("QUALITY INVESTIGATION COMPLETED")
print("=" * 80)
