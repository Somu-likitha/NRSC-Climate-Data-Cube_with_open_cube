
import os
import rasterio

source = (
    'NETCDF:"C:\\nrsc\\nices_swsw25_20201001'
    '\\S1L2WSC20201001_25.nc":zonal_wind'
)

output = r"C:\nrsc\odc_rasters\20201001\zonal_wind.tif"

os.makedirs(os.path.dirname(output), exist_ok=True)

with rasterio.open(source) as src:

    profile = {
        "driver": "GTiff",
        "width": src.width,
        "height": src.height,
        "count": 1,
        "dtype": src.dtypes[0],
        "crs": "EPSG:4326",
        "transform": src.transform,
        "nodata": src.nodata,
        "compress": "LZW"
    }

    values = src.read(1)

    with rasterio.open(output, "w", **profile) as dst:
        dst.write(values, 1)

print("GeoTIFF created:", output)

with rasterio.open(output) as check:
    print("\nVERIFICATION")
    print("CRS:", check.crs)
    print("Dimensions:", check.width, "x", check.height)
    print("Transform:", check.transform)
    print("Bounds:", check.bounds)
    print("NoData:", check.nodata)
    print("Data type:", check.dtypes[0])
    print("Valid cells:", int(check.read_masks(1).astype(bool).sum()))
