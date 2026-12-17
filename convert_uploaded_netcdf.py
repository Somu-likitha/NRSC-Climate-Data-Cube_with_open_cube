
from pathlib import Path
from datetime import datetime, timezone
import uuid

import numpy as np
import xarray as xr
import rasterio
from rasterio.transform import Affine
from rasterio.crs import CRS


# --------------------------------------------------
# 1. PATHS AND PRODUCT CONFIGURATION
# --------------------------------------------------

SOURCE_FILE = Path(
    r"C:\nrsc\uploads\incoming\663c4a24289e4ed98021f072be78d171.nc"
)

RASTER_ROOT = Path(r"C:\nrsc\odc_rasters_final")
METADATA_ROOT = Path(r"C:\nrsc\metadata_geotiff")

NODATA = -9999.0
RESOLUTION = 0.25

# Same provisional CRS convention as existing datasets.
TARGET_CRS = CRS.from_epsg(4326)

VARIABLES = [
    "zonal_wind",
    "zonal_wind_error",
    "meridional_wind",
    "meridional_wind_error",
    "zonal_wind_stress",
    "meridional_wind_stress",
    "wind_stress_curl",
]

EXPECTED_LATITUDE = np.arange(-89.75, 89.75 + 0.001, 0.25)
EXPECTED_LONGITUDE = np.arange(0.125, 359.875 + 0.001, 0.25)

TRANSFORM = Affine(
    0.25, 0, 0,
    0, -0.25, 89.875
)


# --------------------------------------------------
# 2. CHECK SOURCE FILE
# --------------------------------------------------

if not SOURCE_FILE.exists():
    raise FileNotFoundError(f"Source file not found: {SOURCE_FILE}")

print("Opening uploaded NetCDF:", SOURCE_FILE.name)

with xr.open_dataset(
    SOURCE_FILE,
    decode_times=False,
    mask_and_scale=True
) as ds:

    missing = [v for v in VARIABLES if v not in ds.data_vars]
    if missing:
        raise ValueError(f"Missing variables: {missing}")

    if not all(
        dim in ds.sizes
        for dim in ["latitude", "longitude", "day"]
    ):
        raise ValueError("Required dimensions are missing.")

    if ds.sizes["latitude"] != 719:
        raise ValueError("Unexpected latitude dimension.")

    if ds.sizes["longitude"] != 1440:
        raise ValueError("Unexpected longitude dimension.")

    if ds.sizes["day"] != 1:
        raise ValueError("Expected exactly one daily observation.")

    product_date_text = ds.attrs.get("Product Date")

    if not product_date_text:
        raise ValueError("Product Date is missing.")

    product_date = datetime.strptime(
        product_date_text.strip(),
        "%d-%b-%Y"
    ).date()

    date_string = product_date.strftime("%Y-%m-%d")
    date_folder = product_date.strftime("%Y%m%d")

    latitude = np.asarray(ds["latitude"].values, dtype=np.float64)
    longitude = np.asarray(ds["longitude"].values, dtype=np.float64)

    lat_diff = np.diff(latitude)
    lon_diff = np.diff(longitude)

    if not (
        np.all(lat_diff > 0) or np.all(lat_diff < 0)
    ):
        raise ValueError("Latitude must be strictly monotonic.")

    if not (
        np.all(lon_diff > 0) or np.all(lon_diff < 0)
    ):
        raise ValueError("Longitude must be strictly monotonic.")

    if not np.allclose(np.abs(lat_diff), RESOLUTION, atol=1e-6):
        raise ValueError("Unexpected latitude resolution.")

    if not np.allclose(np.abs(lon_diff), RESOLUTION, atol=1e-6):
        raise ValueError("Unexpected longitude resolution.")

    if not np.allclose(
        np.sort(latitude), EXPECTED_LATITUDE, atol=1e-6
    ):
        raise ValueError("Latitude coordinates do not match the existing grid.")

    if not np.allclose(
        np.sort(longitude), EXPECTED_LONGITUDE, atol=1e-6
    ):
        raise ValueError("Longitude coordinates do not match the existing grid.")

    raster_dir = RASTER_ROOT / date_folder
    metadata_file = METADATA_ROOT / f"scatsat_{date_folder}.odc-metadata.yaml"

    # Prevent accidental overwrite of existing output.
    if raster_dir.exists() or metadata_file.exists():
        raise FileExistsError(
            f"Output already exists for {date_string}. "
            "Check for an existing ODC dataset before proceeding."
        )

    raster_dir.mkdir(parents=True, exist_ok=False)
    METADATA_ROOT.mkdir(parents=True, exist_ok=True)

    print("Product date:", date_string)
    print("Latitude ascending:", bool(np.all(lat_diff > 0)))
    print("Longitude ascending:", bool(np.all(lon_diff > 0)))


    # --------------------------------------------------
    # 3. CONVERT ALL SEVEN VARIABLES
    # --------------------------------------------------

    generated_measurements = []

    try:
        for variable in VARIABLES:

            print(f"\nConverting: {variable}")

            
            data_array = ds[variable]

            # Accept either 2D or 3D measurement arrays.
            if set(data_array.dims) == {"latitude", "longitude"}:

                # This variable is already a 2D daily array.
                data_array = data_array.transpose(
                    "latitude", "longitude"
                )

            elif set(data_array.dims) == {
                "day", "latitude", "longitude"
            }:

                # Select the only daily observation.
                if data_array.sizes["day"] != 1:
                    raise ValueError(
                        f"Expected one day for {variable}"
                    )

                data_array = data_array.isel(day=0)
                data_array = data_array.transpose(
                    "latitude", "longitude"
                )

            else:
                raise ValueError(
                    f"Unsupported dimensions for {variable}: "
                    f"{data_array.dims}"
                )


            # xarray applies _FillValue masking and scale_factor
            # when mask_and_scale=True.
            values = np.asarray(
                data_array.values,
                dtype=np.float64
            )

            # Normalize latitude to north-to-south raster rows.
            if latitude[0] < latitude[-1]:
                values = values[::-1, :]

            # Normalize longitude to west-to-east raster columns.
            if longitude[0] > longitude[-1]:
                values = values[:, ::-1]

            # Convert masked/invalid values to GeoTIFF NoData.
            values[~np.isfinite(values)] = NODATA

            output_path = raster_dir / f"{variable}.tif"

            with rasterio.open(
                output_path,
                "w",
                driver="GTiff",
                height=719,
                width=1440,
                count=1,
                dtype="float64",
                crs=TARGET_CRS,
                transform=TRANSFORM,
                nodata=NODATA,
                compress="deflate"
            ) as dst:
                dst.write(values, 1)
                dst.set_band_description(1, variable)

            valid = values != NODATA

            if np.any(valid):
                print("  Valid pixels:", int(valid.sum()))
                print("  Minimum:", float(values[valid].min()))
                print("  Maximum:", float(values[valid].max()))
                print("  Mean:", float(values[valid].mean()))
            else:
                print("  WARNING: No valid pixels.")

            generated_measurements.append(variable)

        if len(generated_measurements) != 7:
            raise RuntimeError("Not all seven GeoTIFFs were generated.")

        # --------------------------------------------------
        # 4. GENERATE ODC METADATA
        # --------------------------------------------------

        dataset_id = str(uuid.uuid4())
        processing_time = datetime.now(
            timezone.utc
        ).replace(microsecond=0).isoformat().replace("+00:00", "Z")

        metadata_lines = [
            f"id: {dataset_id}",
            "",
            "$schema: https://schemas.opendatacube.org/dataset",
            "",
            f"label: SCATSAT_Ocean_Wind_{date_folder}_GeoTIFF",
            "",
            "product:",
            "  name: scatsat_ocean_wind_geotiff",
            "",
            "crs: EPSG:4326",
            "",
            "grids:",
            "  default:",
            "    shape:",
            "      - 719",
            "      - 1440",
            "    transform:",
            "      - 0.25",
            "      - 0",
            "      - 0",
            "      - 0",
            "      - -0.25",
            "      - 89.875",
            "      - 0",
            "      - 0",
            "      - 1",
            "",
            "properties:",
            f"  datetime: {date_string}T00:00:00Z",
            f"  odc:processing_datetime: {processing_time}",
            "  odc:file_format: GeoTIFF",
            "",
            "measurements:",
        ]

        for variable in VARIABLES:
            raster_path = (
                raster_dir / f"{variable}.tif"
            ).as_posix()

            metadata_lines.extend([
                f"  {variable}:",
                f"    path: '{raster_path}'",
                ""
            ])

        metadata_file.write_text(
            "\n".join(metadata_lines),
            encoding="utf-8"
        )

        print("\n========== CONVERSION SUCCESS ==========")
        print("Date:", date_string)
        print("Dataset ID:", dataset_id)
        print("GeoTIFF directory:", raster_dir)
        print("Metadata file:", metadata_file)
        print("Measurements generated:", len(generated_measurements))

    except Exception:
        # Remove incomplete outputs so they cannot be mistaken
        # for a complete daily dataset.
        import shutil
        shutil.rmtree(raster_dir, ignore_errors=True)

        if metadata_file.exists():
            metadata_file.unlink()

        raise
