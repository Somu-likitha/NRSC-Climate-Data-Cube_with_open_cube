
import rasterio
import xarray as xr
import os

nc_file = r"C:\nrsc\nices_swsw25_20201001\S1L2WSC20201001_25.nc"

variables = [
    "zonal_wind",
    "zonal_wind_error",
    "meridional_wind",
    "meridional_wind_error",
    "zonal_wind_stress",
    "meridional_wind_stress",
    "wind_stress_curl"
]

print("=" * 65)
print("SCATSAT NETCDF GRID VALIDATION")
print("=" * 65)

for variable in variables:
    uri = f'NETCDF:"{nc_file}":{variable}'

    with rasterio.open(uri) as src:
        print("\nVariable:", variable)
        print("Dimensions:", src.width, "x", src.height)
        print("Bounds:", src.bounds)
        print("Transform:", src.transform)
        print("CRS:", src.crs)
        print("NoData:", src.nodata)

print("\n" + "=" * 65)
print("ORIGINAL NETCDF COORDINATES")
print("=" * 65)

ds = xr.open_dataset(nc_file, decode_times=False)

print("Dimensions:", dict(ds.sizes))
print("Latitude minimum:", float(ds.latitude.min()))
print("Latitude maximum:", float(ds.latitude.max()))
print("Longitude minimum:", float(ds.longitude.min()))
print("Longitude maximum:", float(ds.longitude.max()))

print("\nLatitude attributes:", ds.latitude.attrs)
print("Longitude attributes:", ds.longitude.attrs)

print("\nGlobal attributes:")
for key in ["Product Date", "Resolution", "Conventions"]:
    print(key, ":", ds.attrs.get(key))

ds.close()

print("\nGRID VALIDATION COMPLETED")
