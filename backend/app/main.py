import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from datacube import Datacube
from datetime import datetime
from datacube.utils.geometry import GeoBox, CRS as ODC_CRS
from rasterio.crs import CRS as RasterioCRS
from rasterio.transform import Affine
from fastapi import Query
import io
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import os
import subprocess
import rasterio
import uuid
import shutil
import xarray as xr
import subprocess
from datetime import timezone
import shutil
import threading
from datetime import timedelta
from fastapi.concurrency import run_in_threadpool

from pathlib import Path
from fastapi import UploadFile, File

from fastapi.responses import StreamingResponse

app = FastAPI(
    title="NRSC SCATSAT Climate Data Cube API",
    description="Backend API for daily SCATSAT Ocean Wind data",
    version="1.0.0"
)

# Allow the React frontend to communicate with this API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict this when deploying.
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Connect to the existing ODC database.
dc = Datacube(
    app="scatsat_climate_cube_api",
    config=r"C:\nrsc\datacube_wind.conf"
)

PRODUCT = "scatsat_ocean_wind_geotiff"

VARIABLES = {
    "zonal_wind": {
        "label": "Zonal Wind",
        "units": "m/s"
    },
    "zonal_wind_error": {
        "label": "Zonal Wind Error",
        "units": "Normalized"
    },
    "meridional_wind": {
        "label": "Meridional Wind",
        "units": "m/s"
    },
    "meridional_wind_error": {
        "label": "Meridional Wind Error",
        "units": "Normalized"
    },
    "zonal_wind_stress": {
        "label": "Zonal Wind Stress",
        "units": "N/m²"
    },
    "meridional_wind_stress": {
        "label": "Meridional Wind Stress",
        "units": "N/m²"
    },
    "wind_stress_curl": {
        "label": "Wind Stress Curl",
        "units": "N/m³"
    }
}



UPLOAD_ROOT = Path(r"C:\nrsc\uploads")
INCOMING_DIR = UPLOAD_ROOT / "incoming"
PROCESSED_DIR = UPLOAD_ROOT / "processed"
REJECTED_DIR = UPLOAD_ROOT / "rejected"

for folder in [INCOMING_DIR, PROCESSED_DIR, REJECTED_DIR]:
    folder.mkdir(parents=True, exist_ok=True)

TARGET_CRS = RasterioCRS.from_epsg(4326)

SOURCE_GRID = GeoBox(
    1440,
    719,
    Affine(0.25, 0, 0, 0, -0.25, 89.875),
    ODC_CRS("EPSG:4326")
)


UPLOAD_LOCK = threading.Lock()

RASTER_ROOT = Path(r"C:\nrsc\odc_rasters_final")
METADATA_ROOT = Path(r"C:\nrsc\metadata_geotiff")
ODC_CONFIG = r"C:\nrsc\datacube_wind.conf"

NODATA = -9999.0
RESOLUTION = 0.25

EXPECTED_LATITUDE = np.arange(-89.75, 89.75 + 0.001, 0.25)
EXPECTED_LONGITUDE = np.arange(0.125, 359.875 + 0.001, 0.25)

TRANSFORM = Affine(
    0.25, 0, 0,
    0, -0.25, 89.875
)


def extract_product_date(source_file: Path):
    """Read and parse the Product Date from a NetCDF file."""

    with xr.open_dataset(
        source_file,
        decode_times=False,
        mask_and_scale=False
    ) as ds:

        product_date_text = ds.attrs.get("Product Date")

        if not product_date_text:
            raise ValueError("Product Date is missing.")

        try:
            product_date = datetime.strptime(
                str(product_date_text).strip(),
                "%d-%b-%Y"
            ).date()
        except ValueError:
            raise ValueError(
                f"Invalid Product Date format: {product_date_text}"
            )

        return product_date


def is_date_already_indexed(product_date):
    """Prevent duplicate daily datasets in the ODC product."""

    existing_datasets = dc.find_datasets(product=PRODUCT)

    for dataset in existing_datasets:
        time_range = dataset.metadata.fields.get("time")

        if time_range and time_range.begin.date() == product_date:
            return True

    return False


def convert_netcdf_to_odc(source_file: Path):
    """
    Convert one validated daily NetCDF file into seven GeoTIFFs
    and generate its ODC dataset metadata.
    """

    with xr.open_dataset(
        source_file,
        decode_times=False,
        mask_and_scale=True
    ) as ds:

        missing = [
            variable for variable in REQUIRED_VARIABLES
            if variable not in ds.data_vars
        ]

        if missing:
            raise ValueError(f"Missing variables: {missing}")

        if not all(
            dimension in ds.sizes
            for dimension in ["latitude", "longitude", "day"]
        ):
            raise ValueError("Required dimensions are missing.")

        if (
            ds.sizes["latitude"] != 719
            or ds.sizes["longitude"] != 1440
            or ds.sizes["day"] != 1
        ):
            raise ValueError("Unexpected NetCDF grid dimensions.")

        product_date_text = ds.attrs.get("Product Date")

        if not product_date_text:
            raise ValueError("Product Date is missing.")

        product_date = datetime.strptime(
            str(product_date_text).strip(),
            "%d-%b-%Y"
        ).date()

        date_string = product_date.strftime("%Y-%m-%d")
        date_folder = product_date.strftime("%Y%m%d")

        latitude = np.asarray(
            ds["latitude"].values,
            dtype=np.float64
        )

        longitude = np.asarray(
            ds["longitude"].values,
            dtype=np.float64
        )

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

        if not np.allclose(
            np.abs(lat_diff), RESOLUTION, atol=1e-6
        ):
            raise ValueError("Unexpected latitude resolution.")

        if not np.allclose(
            np.abs(lon_diff), RESOLUTION, atol=1e-6
        ):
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
        metadata_file = (
            METADATA_ROOT /
            f"scatsat_{date_folder}.odc-metadata.yaml"
        )

        if raster_dir.exists() or metadata_file.exists():
            raise FileExistsError(
                f"Output already exists for {date_string}. "
                "Existing outputs will not be overwritten."
            )

        RASTER_ROOT.mkdir(parents=True, exist_ok=True)
        METADATA_ROOT.mkdir(parents=True, exist_ok=True)
        raster_dir.mkdir(parents=True, exist_ok=False)

        generated_measurements = []

        try:
            for variable in REQUIRED_VARIABLES:

                data_array = ds[variable]

                if set(data_array.dims) == {
                    "latitude", "longitude"
                }:
                    data_array = data_array.transpose(
                        "latitude", "longitude"
                    )

                elif set(data_array.dims) == {
                    "day", "latitude", "longitude"
                }:
                    if data_array.sizes["day"] != 1:
                        raise ValueError(
                            f"Expected one day for {variable}."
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

                values = np.asarray(
                    data_array.values,
                    dtype=np.float64
                )

                if latitude[0] < latitude[-1]:
                    values = values[::-1, :]

                if longitude[0] > longitude[-1]:
                    values = values[:, ::-1]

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

                generated_measurements.append(variable)

            if len(generated_measurements) != 7:
                raise RuntimeError(
                    "Not all seven GeoTIFFs were generated."
                )

            dataset_id = str(uuid.uuid4())

            processing_time = datetime.now(
                timezone.utc
            ).replace(microsecond=0).isoformat().replace(
                "+00:00", "Z"
            )

            metadata_lines = [
                f"id: {dataset_id}",
                "",
                "$schema: https://schemas.opendatacube.org/dataset",
                "",
                f"label: SCATSAT_Ocean_Wind_{date_folder}_GeoTIFF",
                "",
                "product:",
                f"  name: {PRODUCT}",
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
                "measurements:"
            ]

            for variable in REQUIRED_VARIABLES:

                raster_path = (
                    raster_dir / f"{variable}.tif"
                ).as_posix()

                metadata_lines.extend([
                    f"  {variable}:",
                    f"    path: '{raster_path}'"
                ])

            metadata_file.write_text(
                "\n".join(metadata_lines) + "\n",
                encoding="utf-8"
            )

            return {
                "product_date": date_string,
                "date_folder": date_folder,
                "dataset_id": dataset_id,
                "raster_dir": raster_dir,
                "metadata_file": metadata_file
            }

        except Exception:
            shutil.rmtree(raster_dir, ignore_errors=True)

            if metadata_file.exists():
                metadata_file.unlink()

            raise


def index_and_verify_dataset(metadata_file, product_date, dataset_id):
    """Index the generated metadata in ODC and verify the dataset."""

    command = [
        "datacube",
        "-C", ODC_CONFIG,
        "dataset", "add",
        "-p", PRODUCT,
        str(metadata_file)
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=300
    )

    if result.returncode != 0:
        raise RuntimeError(
            "ODC indexing failed. "
            f"Output: {result.stdout}\n"
            f"Error: {result.stderr}"
        )

    # Verify the newly indexed dataset in the ODC database.
    indexed_datasets = dc.find_datasets(product=PRODUCT)

    for dataset in indexed_datasets:
        time_range = dataset.metadata.fields.get("time")

        if (
            str(dataset.id) == str(dataset_id)
            and time_range
            and time_range.begin.date() == product_date
        ):
            return {
                "indexed": True,
                "dataset_id": str(dataset.id),
                "product_date": product_date.isoformat(),
                "message": "Dataset successfully indexed and verified in ODC."
            }

    raise RuntimeError(
        "ODC command completed, but the expected dataset "
        "could not be verified in the database."
    )


def ingest_netcdf_file(source_file: Path, original_name: str):
    """Convert, index, verify and archive one validated NetCDF file."""

    # 1. Extract the actual product date.
    product_date = extract_product_date(source_file)

    # 2. Prevent duplicate daily datasets.
    if is_date_already_indexed(product_date):
        raise ValueError(
            f"A dataset for {product_date.isoformat()} "
            "is already indexed in ODC."
        )

    # 3. Convert NetCDF into seven GeoTIFFs and generate metadata.
    conversion = convert_netcdf_to_odc(source_file)

    # 4. Index the generated metadata and verify in ODC.
    indexing = index_and_verify_dataset(
        conversion["metadata_file"],
        product_date,
        conversion["dataset_id"]
    )

    if not indexing["indexed"]:
        raise RuntimeError("ODC indexing verification failed.")

    # 5. Archive the original NetCDF only after successful indexing.
    archive_path = PROCESSED_DIR / original_name

    if archive_path.exists():
        archive_path = (
            PROCESSED_DIR /
            f"{Path(original_name).stem}_{uuid.uuid4().hex[:8]}.nc"
        )

    shutil.move(str(source_file), str(archive_path))

    return {
        "status": "ingested",
        "product_date": product_date.isoformat(),
        "dataset_id": indexing["dataset_id"],
        "raster_directory": str(conversion["raster_dir"]),
        "metadata_file": str(conversion["metadata_file"]),
        "archived_file": str(archive_path),
        "message": "NetCDF converted, indexed and verified successfully."
    }

total_size = 0
file_staged = False

@app.get("/")
def home():
    return {
        "project": "NRSC SCATSAT Climate Data Cube",
        "status": "Backend running",
        "version": "1.0.0"
    }


@app.get("/api/health")
def health():
    try:
        datasets = dc.find_datasets(product=PRODUCT)

        return {
            "status": "healthy",
            "odc_connection": "connected",
            "product": PRODUCT,
            "active_dataset_count": len(datasets)
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )



@app.get("/api/datasets")
def get_datasets():
    try:
        datasets = dc.find_datasets(product=PRODUCT)

        results = []

        for dataset in datasets:
            time_range = dataset.metadata.fields.get("time")

            results.append({
                "id": str(dataset.id),
                "date": (
                    time_range.begin.strftime("%Y-%m-%d")
                    if time_range else None
                ),
                "product": dataset.product.name,
                "status": "active"
            })

        results.sort(
            key=lambda item: item["date"] or ""
        )

        return {
            "total_datasets": len(results),
            "datasets": results
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )



@app.get("/api/variables")
def get_variables():
    return {
        "total_variables": len(VARIABLES),
        "variables": [
            {
                "name": name,
                **details
            }
            for name, details in VARIABLES.items()
        ]
    }


@app.get("/api/config")
def get_cube_config():
    datasets = dc.find_datasets(product=PRODUCT)

    available_dates = sorted({
        dataset.metadata.fields["time"].begin.date().isoformat()
        for dataset in datasets
    })
    return {
        "product": PRODUCT,
        "dates": available_dates,
        "grid": {
            "rows": 719,
            "columns": 1440,
            "resolution_degrees": 0.25,
            "crs": "EPSG:4326 (provisional assumption)"
        },
        "variables": list(VARIABLES.keys())
    }


@app.get("/api/validation")
def get_validation():
    try:
        validation_results = []
        total_cells = 719 * 1440

        # Retrieve all active datasets for this product.
        indexed_datasets = dc.find_datasets(product=PRODUCT)

        dataset_dates = sorted({
            dataset.metadata.fields["time"].begin.strftime("%Y-%m-%d")
            for dataset in indexed_datasets
            if dataset.metadata.fields.get("time") is not None
        })

        total_datasets = len(dataset_dates)

        if total_datasets == 0:
            raise ValueError("No datasets found for this product.")

        # ODC uses an exclusive upper time boundary.
        start_date = dataset_dates[0]
        end_date = str(
            np.datetime64(dataset_dates[-1]) + np.timedelta64(1, "D")
        )

        for measurement, details in VARIABLES.items():

            cube = dc.load(
                product=PRODUCT,
                time=(start_date, end_date),
                measurements=[measurement],
                like=SOURCE_GRID
            )

            try:
                variable = cube[measurement]

                if variable.sizes.get("time", 0) != total_datasets:
                    raise ValueError(
                        f"Expected {total_datasets} dates for {measurement}, "
                        f"but ODC returned "
                        f"{variable.sizes.get('time', 0)}."
                    )

                daily_results = []

                for index, date_value in enumerate(cube.time.values):

                    date_text = str(date_value)[:10]

                    array = np.asarray(
                        variable.isel(time=index).values
                    )

                    valid_mask = np.isfinite(array) & (array != -9999)
                    valid_values = array[valid_mask]

                    valid_count = int(valid_mask.sum())
                    missing_count = total_cells - valid_count

                    if valid_count == 0:
                        minimum = None
                        maximum = None
                        mean = None
                    else:
                        minimum = float(valid_values.min())
                        maximum = float(valid_values.max())
                        mean = float(valid_values.mean())

                    valid_percentage = (
                        valid_count / total_cells
                    ) * 100

                    daily_results.append({
                        "date": date_text,
                        "valid_cells": valid_count,
                        "missing_cells": missing_count,
                        "valid_percentage": round(valid_percentage, 3),
                        "missing_percentage": round(
                            100 - valid_percentage, 3
                        ),
                        "minimum": minimum,
                        "maximum": maximum,
                        "mean": mean
                    })

            finally:
                cube.close()

            validation_results.append({
                "measurement": measurement,
                "label": details["label"],
                "units": details["units"],
                "daily_statistics": daily_results
            })

        # Comparative quality screening across available dates.
        warnings = []

        for result in validation_results:

            measurement = result["measurement"]
            days = result["daily_statistics"]

            for index, day in enumerate(days):

                other_days = [
                    other for j, other in enumerate(days)
                    if j != index
                ]

                for metric in ["minimum", "maximum"]:

                    current_value = day[metric]

                    other_values = [
                        abs(other[metric])
                        for other in other_days
                        if other[metric] is not None
                    ]

                    if current_value is None or not other_values:
                        continue

                    reference = float(np.median(other_values))

                    if (
                        reference > 0
                        and abs(current_value) > 2.5 * reference
                    ):
                        warnings.append({
                            "date": day["date"],
                            "measurement": measurement,
                            "metric": metric,
                            "value": current_value,
                            "warning": (
                                "Unusually large absolute extreme "
                                "compared with the other available "
                                "daily records. Requires review; "
                                "not automatically invalid."
                            )
                        })

        return {
            "product": PRODUCT,
            "total_datasets": total_datasets,
            "total_measurements": len(VARIABLES),
            "total_date_measurement_combinations": (
                total_datasets * len(VARIABLES)
            ),
            "grid": {
                "rows": 719,
                "columns": 1440,
                "cells_per_date": total_cells
            },
            "validation_results": validation_results,
            "quality_warnings": warnings,
            "warning_method": (
                "Comparative screening against other available "
                "daily records using a 2.5x absolute-extreme rule. "
                "This is not an official product quality threshold."
            )
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )

@app.get("/api/point-query")
def point_query(
    latitude: float = Query(..., ge=-89.875, le=89.875),
    longitude: float = Query(..., ge=0, le=359.875),
    date: str = Query(...),
    measurement: str = Query(...)
):

    # Validate requested measurement
    if measurement not in VARIABLES:
        raise HTTPException(
            status_code=400,
            detail="Invalid measurement name."
        )

    # Validate date
    try:
        requested_date = datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Date must use YYYY-MM-DD format."
        )

    available_dates = {
    dataset.metadata.fields["time"].begin.date().isoformat()
    for dataset in dc.find_datasets(product=PRODUCT)
    }

    if date not in available_dates:
        raise HTTPException(
            status_code=400,
            detail="No dataset is available for the selected date."
        )

    try:
        cube = dc.load(
            product=PRODUCT,
            time=(date, date),
            measurements=[measurement],
            like=SOURCE_GRID
        )

        if cube.sizes.get("time", 0) == 0:
            raise HTTPException(
                status_code=404,
                detail="No dataset found for the selected date."
            )

        # Convert geographic coordinate to nearest grid-cell index.
        row = int(np.floor((89.875 - latitude) / 0.25))
        col = int(np.floor(longitude / 0.25))

        row = max(0, min(row, 718))
        col = max(0, min(col, 1439))

        value = float(
            cube[measurement].isel(
                time=0,
                latitude=row,
                longitude=col
            ).values
        )

        cube.close()

        if not np.isfinite(value) or value == -9999:
            return {
                "status": "no_data",
                "message": "No valid measurement at the nearest grid cell.",
                "requested_location": {
                    "latitude": latitude,
                    "longitude": longitude
                },
                "grid_cell": {
                    "row": row,
                    "column": col,
                    "latitude": round(89.75 - row * 0.25, 5),
                    "longitude": round(0.125 + col * 0.25, 5)
                },
                "date": date,
                "measurement": measurement
            }

        return {
            "status": "success",
            "date": date,
            "measurement": measurement,
            "label": VARIABLES[measurement]["label"],
            "units": VARIABLES[measurement]["units"],
            "requested_location": {
                "latitude": latitude,
                "longitude": longitude
            },
            "grid_cell": {
                "row": row,
                "column": col,
                "latitude": round(89.75 - row * 0.25, 5),
                "longitude": round(0.125 + col * 0.25, 5)
            },
            "value": value
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@app.get("/api/raster")
def get_raster(
    date: str = Query(...),
    measurement: str = Query(...)
):
    if measurement not in VARIABLES:
        raise HTTPException(
            status_code=400,
            detail="Invalid measurement name."
        )

    available_dates = {
    dataset.metadata.fields["time"].begin.date().isoformat()
    for dataset in dc.find_datasets(product=PRODUCT)
    }

    if date not in available_dates:
        raise HTTPException(
            status_code=400,
            detail="No dataset is available for the selected date."
        )

    try:
        cube = dc.load(
            product=PRODUCT,
            time=(date, date),
            measurements=[measurement],
            like=SOURCE_GRID
        )

        if cube.sizes.get("time", 0) == 0:
            raise HTTPException(
                status_code=404,
                detail="No dataset found for the selected date."
            )

        data = cube[measurement].isel(time=0).values
        cube.close()

        data = np.asarray(data, dtype=np.float64)
        data[(~np.isfinite(data)) | (data == -9999)] = np.nan

        if np.all(np.isnan(data)):
            raise HTTPException(
                status_code=404,
                detail="No valid raster data available."
            )

        vmin, vmax = np.nanpercentile(data, [2, 98])

        if vmin == vmax:
            vmin = np.nanmin(data)
            vmax = np.nanmax(data)

        fig, ax = plt.subplots(figsize=(14, 6))

        image = ax.imshow(
            data,
            extent=[0, 360, -89.875, 89.875],
            origin="upper",
            cmap="viridis",
            vmin=vmin,
            vmax=vmax,
            aspect="auto"
        )

        colorbar = fig.colorbar(image, ax=ax, shrink=0.8)
        colorbar.set_label(VARIABLES[measurement]["units"])

        ax.set_title(
            f"{VARIABLES[measurement]['label']} - {date}"
        )
        ax.set_xlabel("Longitude (degrees)")
        ax.set_ylabel("Latitude (degrees)")
        ax.set_xlim(0, 360)
        ax.set_ylim(-89.875, 89.875)

        fig.tight_layout()

        image_buffer = io.BytesIO()
        fig.savefig(
            image_buffer,
            format="png",
            dpi=120,
            bbox_inches="tight"
        )
        plt.close(fig)

        image_buffer.seek(0)

        return StreamingResponse(
            image_buffer,
            media_type="image/png",
            headers={
                "Content-Disposition": "inline; filename=wind_map.png"
            }
        )

    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


MAX_UPLOAD_BYTES = 500 * 1024 * 1024

REQUIRED_VARIABLES = [
    "zonal_wind",
    "zonal_wind_error",
    "meridional_wind",
    "meridional_wind_error",
    "zonal_wind_stress",
    "meridional_wind_stress",
    "wind_stress_curl"
]


@app.post("/api/upload-netcdf")
async def upload_netcdf(files: list[UploadFile] = File(...)):
    results = []

    for upload in files:
        original_name = Path(upload.filename or "unknown.nc").name

        if not original_name.lower().endswith(".nc"):
            results.append({
                "filename": original_name,
                "status": "rejected",
                "message": "Only .nc files are accepted."
            })
            await upload.close()
            continue

        file_id = uuid.uuid4().hex
        temp_path = INCOMING_DIR / f"{file_id}.part"
        final_path = INCOMING_DIR / f"{file_id}.nc"

        total_size = 0

        try:
            # Save the uploaded file in chunks.
            with open(temp_path, "wb") as output:
                while True:
                    chunk = await upload.read(1024 * 1024)

                    if not chunk:
                        break

                    total_size += len(chunk)

                    if total_size > MAX_UPLOAD_BYTES:
                        raise ValueError(
                            "File exceeds the 500 MB upload limit."
                        )

                    output.write(chunk)

            if total_size == 0:
                raise ValueError("The uploaded file is empty.")

            # Validate the NetCDF structure.
            with xr.open_dataset(
                temp_path,
                decode_times=False,
                mask_and_scale=False
            ) as ds:

                missing_variables = [
                    name for name in REQUIRED_VARIABLES
                    if name not in ds.data_vars
                ]

                if missing_variables:
                    raise ValueError(
                        "Missing required variables: "
                        + ", ".join(missing_variables)
                    )

                required_dimensions = {
                    "latitude", "longitude", "day"
                }

                missing_dimensions = (
                    required_dimensions - set(ds.sizes.keys())
                )

                if missing_dimensions:
                    raise ValueError(
                        "Missing dimensions: "
                        + ", ".join(sorted(missing_dimensions))
                    )

                if ds.sizes["latitude"] != 719:
                    raise ValueError("Unexpected latitude dimension.")

                if ds.sizes["longitude"] != 1440:
                    raise ValueError("Unexpected longitude dimension.")

                if ds.sizes["day"] != 1:
                    raise ValueError(
                        "Expected one daily observation per file."
                    )

                product_date = ds.attrs.get("Product Date")

                if not product_date:
                    raise ValueError(
                        "Product Date metadata is missing."
                    )

                latitude = ds["latitude"].values
                longitude = ds["longitude"].values

                if latitude.size != 719 or longitude.size != 1440:
                    raise ValueError("Invalid coordinate arrays.")

                lat_diff = np.diff(latitude)
                lon_diff = np.diff(longitude)

                lat_valid = (
                    np.all(lat_diff > 0) or
                    np.all(lat_diff < 0)
                )

                lon_valid = (
                    np.all(lon_diff > 0) or
                    np.all(lon_diff < 0)
                )

                if not lat_valid:
                    raise ValueError("Latitude coordinates are not strictly monotonic.")

                if not lon_valid:
                    raise ValueError("Longitude coordinates are not strictly monotonic.")

                if not np.allclose(np.abs(lat_diff), 0.25, atol=1e-6):
                    raise ValueError("Unexpected latitude resolution.")

                if not np.allclose(np.abs(lon_diff), 0.25, atol=1e-6):
                    raise ValueError("Unexpected longitude resolution.")

                if not np.isclose(min(latitude), -89.75, atol=1e-6):
                    raise ValueError("Unexpected minimum latitude.")

                if not np.isclose(max(latitude), 89.75, atol=1e-6):
                    raise ValueError("Unexpected maximum latitude.")

                if not np.isclose(min(longitude), 0.125, atol=1e-6):
                    raise ValueError("Unexpected minimum longitude.")

                if not np.isclose(max(longitude), 359.875, atol=1e-6):
                    raise ValueError("Unexpected maximum longitude.")

                detected_variables = [
                    name for name in REQUIRED_VARIABLES
                    if name in ds.data_vars
                ]

            # Keep validated files in the incoming folder.
            
            # Stage the validated NetCDF file.
            os.replace(temp_path, final_path)
            file_staged = True

            # Convert, index and verify the dataset.
            # The lock prevents simultaneous uploads from indexing
            # duplicate dates.
            with UPLOAD_LOCK:
                ingestion = ingest_netcdf_file(
                    final_path,
                    original_name
                )

            results.append({
                "filename": original_name,
                "status": "ingested",
                "file_id": file_id,
                "size_mb": round(total_size / (1024 * 1024), 2),
                "product_date": ingestion["product_date"],
                "variable_count": len(detected_variables),
                "variables": detected_variables,
                "dataset_id": ingestion["dataset_id"],
                "raster_directory": ingestion["raster_directory"],
                "metadata_file": ingestion["metadata_file"],
                "archived_file": ingestion["archived_file"],
                "message": ingestion["message"]
            })

        except Exception as error:

            # Remove incomplete temporary uploads.
            if temp_path.exists():
                temp_path.unlink()

            # Preserve staged files if conversion or indexing fails.
            if file_staged:
                results.append({
                    "filename": original_name,
                    "status": "ingestion_failed",
                    "file_id": file_id,
                    "stored_path": str(final_path),
                    "message": str(error),
                    "note": (
                        "The uploaded NetCDF is preserved in the "
                        "incoming folder for investigation or retry."
                    )
                })
            else:
                results.append({
                    "filename": original_name,
                    "status": "rejected",
                    "message": str(error)
                })

        finally:
            await upload.close()

    ingested_count = sum(
        1 for item in results
        if item["status"] == "ingested"
    )

    failed_count = sum(
        1 for item in results
        if item["status"] == "ingestion_failed"
    )

    rejected_count = sum(
        1 for item in results
        if item["status"] == "rejected"
    )

    validated_count = ingested_count + failed_count

    return {
        "total_files": len(results),
        "validated_files": validated_count,
        "ingested_files": ingested_count,
        "ingestion_failed_files": failed_count,
        "rejected_files": rejected_count,
        "ingestion_completed": (
            len(results) > 0
            and ingested_count == len(results)
        ),
        "results": results
    }
