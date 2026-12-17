
import rasterio

nc_file = r"C:\nrsc\nices_swsw25_20201001\S1L2WSC20201001_25.nc"

variables = [
    "zonal_wind",
    "meridional_wind",
    "wind_stress_curl"
]

for variable in variables:
    uri = f'NETCDF:"{nc_file}":{variable}'

    print("\nVariable:", variable)

    try:
        with rasterio.open(uri) as src:
            print("Driver:", src.driver)
            print("Width:", src.width)
            print("Height:", src.height)
            print("Bands:", src.count)
            print("CRS:", src.crs)
            print("Transform:", src.transform)
            print("NoData:", src.nodata)

    except Exception as e:
        print("ERROR:", repr(e))
