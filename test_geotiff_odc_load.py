
from datacube import Datacube
import numpy as np

dc = Datacube(
    app="scatsat_geotiff_test",
    config=r"C:\nrsc\datacube_wind.conf"
)

try:
    data = dc.load(
        product="scatsat_geotiff_test",
        time=("2020-10-01", "2020-10-01"),
        measurements=["zonal_wind"],
        output_crs="EPSG:4326",
        resolution=(-0.25, 0.25),
        align=(0.0, 0.125)
    )

    wind = data["zonal_wind"].values
    geobox = data.odc.geobox

    valid = np.isfinite(wind) & (wind != -9999)

    print("FINAL GRID ALIGNMENT TEST")
    print("Shape:", wind.shape)
    print("Transform:", geobox.transform)
    print("Valid cells:", int(valid.sum()))
    print("Missing cells:", int((~valid).sum()))

    print("\nLongitude centres:")
    print("First:", float(data.longitude.values[0]))
    print("Last:", float(data.longitude.values[-1]))
    print("Count:", len(data.longitude))

    print("\nLatitude centres:")
    print("First:", float(data.latitude.values[0]))
    print("Last:", float(data.latitude.values[-1]))
    print("Count:", len(data.latitude))

finally:
    dc.close()
