
import os
import numpy as np
import xarray as xr

ROOT = r"C:\nrsc"

dates = ["20201001", "20201002", "20201003", "20201004"]

print("=" * 75)
print("FOUR-DAY WIND SPEED DISTRIBUTION")
print("=" * 75)

for date in dates:
    path = os.path.join(
        ROOT,
        f"nices_swsw25_{date}",
        f"S1L2WSC{date}_25.nc"
    )

    with xr.open_dataset(
        path, decode_times=False, mask_and_scale=True
    ) as ds:

        u = ds["zonal_wind"].values.squeeze()
        v = ds["meridional_wind"].values.squeeze()

        speed = np.sqrt(u**2 + v**2)
        valid = speed[np.isfinite(speed)]

        print(f"\nDATE: {date}")
        print("Valid wind-speed cells:", len(valid))
        print("Minimum:", np.min(valid))
        print("Maximum:", np.max(valid))
        print("Mean:", np.mean(valid))
        print("Median:", np.median(valid))

        for p in [90, 95, 99, 99.5, 99.9]:
            print(f"{p}th percentile:", np.percentile(valid, p))

        for threshold in [20, 25, 30, 40, 50]:
            count = np.sum(valid > threshold)
            percentage = 100 * count / len(valid)
            print(
                f"Wind speed > {threshold} m/s: "
                f"{count} cells ({percentage:.4f}%)"
            )

        # Inspect the October 4 high-latitude region.
        if date == "20201004":
            lat = ds["latitude"].values
            lon = ds["longitude"].values

            region = (
                (lat[:, None] >= 84.0) &
                (lat[:, None] <= 85.0) &
                (lon[None, :] >= 198.0) &
                (lon[None, :] <= 203.0)
            )

            regional_speed = speed[region]
            regional_speed = regional_speed[
                np.isfinite(regional_speed)
            ]

            print("\nOctober 4 high-latitude region:")
            print("Latitude: 84–85°N")
            print("Longitude: 198–203°E")
            print("Valid cells:", len(regional_speed))

            if len(regional_speed):
                print("Regional minimum:", regional_speed.min())
                print("Regional maximum:", regional_speed.max())
                print("Regional mean:", regional_speed.mean())
                print(
                    "Cells above 40 m/s:",
                    np.sum(regional_speed > 40)
                )

print("\nDISTRIBUTION CHECK COMPLETED")
