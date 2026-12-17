
import rasterio

file_path = (
    r'NETCDF:"C:\nrsc\nices_swsw25_20201001'
    r'\S1L2WSC20201001_25.nc":zonal_wind'
)

print("Testing NetCDF raster directly...")

try:
    with rasterio.open(file_path) as src:
        print("\nRaster opened successfully")
        print("Driver:", src.driver)
        print("Width:", src.width)
        print("Height:", src.height)
        print("CRS:", src.crs)
        print("Transform:", src.transform)
        print("Bounds:", src.bounds)
        print("NoData:", src.nodata)
        print("Band count:", src.count)

except Exception as e:
    print("RASTERIO ERROR:", repr(e))
