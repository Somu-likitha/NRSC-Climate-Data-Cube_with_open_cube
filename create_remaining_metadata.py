
import os
import uuid

ROOT = r"C:\nrsc\metadata_geotiff"

DATES = [
    "20201002",
    "20201003",
    "20201004"
]

PROCESSING_TIME = "2026-12-15T00:00:00Z"

for date in DATES:

    output_file = os.path.join(
        ROOT,
        f"scatsat_{date}.odc-metadata.yaml"
    )

    if os.path.exists(output_file):
        raise FileExistsError(
            f"File already exists. Not overwriting: {output_file}"
        )

    dataset_id = str(uuid.uuid4())

    variables = [
        "zonal_wind",
        "zonal_wind_error",
        "meridional_wind",
        "meridional_wind_error",
        "zonal_wind_stress",
        "meridional_wind_stress",
        "wind_stress_curl"
    ]

    content = f"""id: {dataset_id}

$schema: https://schemas.opendatacube.org/dataset

label: SCATSAT_Ocean_Wind_{date}_GeoTIFF

product:
  name: scatsat_ocean_wind_geotiff

crs: EPSG:4326

grids:
  default:
    shape:
      - 719
      - 1440
    transform:
      - 0.25
      - 0
      - 0
      - 0
      - -0.25
      - 89.875
      - 0
      - 0
      - 1

properties:
  datetime: {date[:4]}-{date[4:6]}-{date[6:8]}T00:00:00Z
  odc:processing_datetime: {PROCESSING_TIME}
  odc:file_format: GeoTIFF

measurements:
"""

    for variable in variables:
        content += (
            f"  {variable}:\n"
            f"    path: C:\\\\nrsc\\\\odc_rasters_final"
            f"\\\\{date}\\\\{variable}.tif\n\n"
        )

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(content)

    print(f"Created: {output_file}")
    print(f"Dataset ID: {dataset_id}")
    print()

print("SUCCESS: Three metadata files generated.")
