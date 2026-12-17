
import os
import numpy as np
import rasterio

ROOT = r"C:\nrsc"
OUTPUT_ROOT = r"C:\nrsc\odc_rasters_final"

DATES = [
    "20201001",
    "20201002",
    "20201003",
    "20201004"
]

VARIABLES = [
    "zonal_wind",
    "zonal_wind_error",
    "meridional_wind",
    "meridional_wind_error",
    "zonal_wind_stress",
    "meridional_wind_stress",
    "wind_stress_curl"
]

# Provisional CRS assumption for the prototype.
OUTPUT_CRS = "EPSG:4326"

if os.path.exists(OUTPUT_ROOT):
    raise FileExistsError(
        f"Output folder already exists: {OUTPUT_ROOT}\n"
        "Rename or inspect it before running this script. "
        "The script will not overwrite an existing output folder."
    )

os.makedirs(OUTPUT_ROOT)

total_files = 0

print("=" * 70)
print("SCATSAT NETCDF TO GEOTIFF CONVERSION")
print("=" * 70)

for date in DATES:

    print(f"\nPROCESSING DATE: {date}")

    nc_file = os.path.join(
        ROOT,
        f"nices_swsw25_{date}",
        f"S1L2WSC{date}_25.nc"
    )

    if not os.path.isfile(nc_file):
        raise FileNotFoundError(nc_file)

    date_folder = os.path.join(OUTPUT_ROOT, date)
    os.makedirs(date_folder)

    for variable in VARIABLES:

        subdataset = f'NETCDF:"{nc_file}":{variable}'

        output_file = os.path.join(
            date_folder,
            f"{variable}.tif"
        )

        with rasterio.open(subdataset) as src:

            if (src.height, src.width) != (719, 1440):
                raise ValueError(
                    f"Unexpected dimensions: {date}, {variable}"
                )

            if src.nodata is None:
                raise ValueError(
                    f"NoData value missing: {date}, {variable}"
                )

            raw = src.read(1)

            nodata = src.nodata
            scale = float(src.scales[0])
            offset = float(src.offsets[0])

            # Scale only valid cells. Never scale the NoData value.
            valid = (
                np.isfinite(raw) &
                (raw != nodata)
            )

            physical = np.full(
                raw.shape,
                nodata,
                dtype=np.float64
            )

            physical[valid] = (
                raw[valid].astype(np.float64) * scale + offset
            )

            profile = {
                "driver": "GTiff",
                "height": src.height,
                "width": src.width,
                "count": 1,
                "dtype": "float64",
                "crs": OUTPUT_CRS,
                "transform": src.transform,
                "nodata": nodata,
                "compress": "deflate",
                "predictor": 3,
                "tiled": True
            }

            with rasterio.open(
                output_file,
                "w",
                **profile
            ) as dst:

                dst.write(physical, 1)

                # Values are already physically scaled.
                dst.scales = (1.0,)
                dst.offsets = (0.0,)

                dst.update_tags(
                    product="NRSC NICES SCATSAT Ocean Wind",
                    product_date=date,
                    variable=variable,
                    source_file=os.path.basename(nc_file),
                    original_scale_factor=str(scale),
                    applied_offset=str(offset),
                    crs_status="Provisional EPSG:4326 assumption"
                )

            # Reopen and verify the generated GeoTIFF.
            with rasterio.open(output_file) as check:

                result = check.read(1)

                output_valid = (
                    np.isfinite(result) &
                    (result != nodata)
                )

                if not np.array_equal(valid, output_valid):
                    raise RuntimeError(
                        f"Valid-data mask mismatch: {output_file}"
                    )

                if not np.allclose(
                    result[valid],
                    physical[valid],
                    rtol=1e-12,
                    atol=1e-15
                ):
                    raise RuntimeError(
                        f"Value verification failed: {output_file}"
                    )

                if check.crs is None:
                    raise RuntimeError(
                        f"CRS missing: {output_file}"
                    )

                if check.transform != src.transform:
                    raise RuntimeError(
                        f"Transform mismatch: {output_file}"
                    )

                if check.scales != (1.0,):
                    raise RuntimeError(
                        f"Unexpected output scale: {output_file}"
                    )

                count = int(output_valid.sum())

                minimum = (
                    float(result[output_valid].min())
                    if count else float("nan")
                )

                maximum = (
                    float(result[output_valid].max())
                    if count else float("nan")
                )

        total_files += 1

        print(
            f"OK | {date} | {variable} | "
            f"Valid: {count} | "
            f"Scale applied: {scale} | "
            f"Min: {minimum:.8g} | "
            f"Max: {maximum:.8g}"
        )

print("\n" + "=" * 70)
print("CONVERSION COMPLETED")
print("Total GeoTIFF files:", total_files)
print("Output folder:", OUTPUT_ROOT)
print("=" * 70)

if total_files != 28:
    raise RuntimeError(
        f"Expected 28 GeoTIFF files, created {total_files}"
    )

print("SUCCESS: All 28 GeoTIFF files passed verification.")
