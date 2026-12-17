
import os
import rasterio
import xarray as xr

ROOT = r"C:\nrsc"

dates = [
    "20201001",
    "20201002",
    "20201003",
    "20201004"
]

variables = [
    "zonal_wind",
    "zonal_wind_error",
    "meridional_wind",
    "meridional_wind_error",
    "zonal_wind_stress",
    "meridional_wind_stress",
    "wind_stress_curl"
]

print("=" * 75)
print("SCATSAT NETCDF VARIABLE INSPECTION")
print("=" * 75)

for date in dates:

    folder = os.path.join(
        ROOT, f"nices_swsw25_{date}"
    )

    nc_file = os.path.join(
        folder, f"S1L2WSC{date}_25.nc"
    )

    print(f"\nDATE: {date}")

    if not os.path.exists(nc_file):
        print("FILE NOT FOUND:", nc_file)
        continue

    # Inspect NetCDF attributes without applying scale factors
    with xr.open_dataset(
        nc_file,
        decode_times=False,
        mask_and_scale=False
    ) as ds:

        for var in variables:

            print(f"\nVariable: {var}")

            if var not in ds:
                print("NOT FOUND")
                continue

            da = ds[var]

            print("Shape:", da.shape)
            print("Data type:", da.dtype)
            print("Attributes:", da.attrs)

            subdataset = f'NETCDF:"{nc_file}":{var}'

            with rasterio.open(subdataset) as src:
                print("Raster CRS:", src.crs)
                print("Raster NoData:", src.nodata)
                print("Raster scales:", src.scales)
                print("Raster offsets:", src.offsets)
                print("Raster dimensions:",
                      src.height, "x", src.width)

print("\nINSPECTION COMPLETED")
