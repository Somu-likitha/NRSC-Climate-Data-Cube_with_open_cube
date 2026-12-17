
import yaml
import rasterio
from pathlib import Path

metadata_file = Path(
    r"C:\nrsc\metadata\scatsat_20201001.odc-metadata.yaml"
)

with open(metadata_file, "r", encoding="utf-8") as f:
    dataset = yaml.safe_load(f)

measurements = dataset["measurements"]

print("Testing October 1 SCATSAT measurements\n")

success = 0
failed = 0

for name, details in measurements.items():
    nc_path = Path(details["path"])
    layer = details["layer"]

    print(f"Variable: {name}")

    if not nc_path.exists():
        print("ERROR: NetCDF file not found")
        failed += 1
        continue

    subdataset = f'NETCDF:"{nc_path}":{layer}'

    try:
        with rasterio.open(subdataset) as src:
            data = src.read(1, masked=True)

            valid_count = int(data.count())

            print("  Driver:", src.driver)
            print("  Dimensions:", src.height, "x", src.width)
            print("  NoData:", src.nodata)
            print("  CRS:", src.crs)
            print("  Valid cells:", valid_count)
            print("  Transform:", src.transform)
            print("  RESULT: SUCCESS")

            success += 1

    except Exception as e:
        print("  RESULT: FAILED")
        print("  Error:", repr(e))
        failed += 1

print("\n========== FINAL RESULT ==========")
print("Successful measurements:", success)
print("Failed measurements:", failed)
print("Total measurements:", len(measurements))
