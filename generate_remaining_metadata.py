
import os
import uuid
import yaml
import xarray as xr
from datetime import datetime

BASE = r"C:\nrsc"
OUT = os.path.join(BASE, "metadata")

os.makedirs(OUT, exist_ok=True)

measurements = [
    "zonal_wind",
    "zonal_wind_error",
    "meridional_wind",
    "meridional_wind_error",
    "zonal_wind_stress",
    "meridional_wind_stress",
    "wind_stress_curl",
]

for day in ["02", "03", "04"]:

    folder = os.path.join(BASE, f"nices_swsw25_202010{day}")
    filename = f"S1L2WSC202010{day}_25.nc"
    nc_path = os.path.join(folder, filename)

    if not os.path.exists(nc_path):
        print("FILE NOT FOUND:", nc_path)
        continue

    with xr.open_dataset(nc_path, decode_times=False) as ds:
        attrs = ds.attrs.copy()

    product_date = datetime.strptime(
        attrs["Product Date"], "%d-%b-%Y"
    )
    creation_date = datetime.strptime(
        attrs["Creation Date"], "%Y/%m/%d %H:%M:%S"
    )

    date_text = product_date.strftime("%Y-%m-%d")
    date_key = product_date.strftime("%Y%m%d")

    measurements_yaml = {}

    for name in measurements:
        measurements_yaml[name] = {
            "path": nc_path.replace("\\", "/"),
            "layer": name
        }

    metadata = {
        "$schema": "https://schemas.opendatacube.org/dataset",
        "id": str(uuid.uuid4()),
        "label": f"SCATSAT_WIND_{date_key}",
        "product": {
            "name": "scatsat_ocean_wind_daily_eo3"
        },
        "crs": "EPSG:4326",
        "grids": {
            "default": {
                "shape": [719, 1440],
                "transform": [
                    0.25, 0, 0,
                    0, -0.25, 89.875,
                    0, 0, 1
                ]
            }
        },
        "properties": {
            "datetime": date_text + "T00:00:00Z",
            "odc:processing_datetime": creation_date.strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            ),
            "odc:file_format": "NetCDF",
            "eo:platform": "SCATSAT",
            "eo:instrument": "Scatterometer"
        },
        "measurements": measurements_yaml,
        "lineage": {
            "source_datasets": {}
        }
    }

    output_file = os.path.join(
        OUT, f"scatsat_202010{day}.odc-metadata.yaml"
    )

    with open(output_file, "w", encoding="utf-8") as f:
        yaml.safe_dump(
            metadata,
            f,
            sort_keys=False,
            allow_unicode=True
        )

    print("CREATED:", output_file)
    print("DATE:", date_text)
    print("ID:", metadata["id"])
    print("MEASUREMENTS:", len(measurements))
    print("-" * 50)

print("Metadata generation completed.")
