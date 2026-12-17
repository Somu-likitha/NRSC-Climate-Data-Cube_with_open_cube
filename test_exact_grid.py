
from datacube import Datacube
from odc.geo import GeoBox, CRS
from affine import Affine
import numpy as np

# Exact original SCATSAT grid
transform = Affine(
    0.25, 0.0, 0.0,
    0.0, -0.25, 89.875
)

source_grid = GeoBox(
    (719, 1440),
    transform,
    CRS("EPSG:4326")
)

print("SOURCE GRID")
print("Shape:", source_grid.shape)
print("Transform:", source_grid.transform)
print("CRS:", source_grid.crs)

dc = Datacube(
    app="scatsat_geotiff_test",
    config=r"C:\nrsc\datacube_wind.conf"
)

try:
    data = dc.load(
        product="scatsat_geotiff_test",
        time=("2020-10-01", "2020-10-01"),
        measurements=["zonal_wind"],
        like=source_grid
    )

    wind = data["zonal_wind"].values

    valid = np.isfinite(wind) & (wind != -9999)

    print("\nEXACT GRID ODC LOAD")
    print("Output shape:", wind.shape)
    print("Valid cells:", int(valid.sum()))
    print("Missing cells:", int((~valid).sum()))
    print("Minimum:", float(wind[valid].min()))
    print("Maximum:", float(wind[valid].max()))
    print("Mean:", float(wind[valid].mean()))

    print("\nOUTPUT GRID")
    print("Transform:", data.odc.geobox.transform)
    print("CRS:", data.odc.geobox.crs)

    assert wind.shape == (1, 719, 1440), "Grid shape mismatch!"
    assert int(valid.sum()) == 660305, "Valid cell count mismatch!"

    print("\nSUCCESS: Exact source grid preserved.")

finally:
    dc.close()
