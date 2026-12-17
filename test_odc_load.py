
from datacube import Datacube
import numpy as np

dc = Datacube(
    app="scatsat_raster_test",
    config=r"C:\nrsc\datacube_wind.conf"
)

try:
    print("Loading October 1 zonal wind from ODC...")

    data = dc.load(
        product="scatsat_ocean_wind_daily_eo3",
        time=("2020-10-01", "2020-10-01"),
        measurements=["zonal_wind"],
        output_crs="EPSG:4326",
        resolution=(-0.25, 0.25)
    )

    wind = data["zonal_wind"].values

    valid = np.isfinite(wind) & (wind != -9999)

    print("\nODC RASTER LOAD RESULTS")
    print("-----------------------")
    print("Dimensions:", data.dims)
    print("Shape:", wind.shape)
    print("Total cells:", wind.size)
    print("Valid cells:", int(valid.sum()))
    print("Missing cells:", int((~valid).sum()))

    if valid.any():
        print("Minimum:", float(wind[valid].min()))
        print("Maximum:", float(wind[valid].max()))
        print("Mean:", float(wind[valid].mean()))
        print("\nSUCCESS: ODC loaded raster measurement.")

    else:
        print("\nWARNING: No valid raster cells returned.")

finally:
    dc.close()

