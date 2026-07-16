"""
ASTER Alteration Mapping Pipeline
==================================

Extracts hydrothermal alteration signatures (iron oxide, clay, phyllic,
propylitic, silica, carbonate) from ASTER VNIR/SWIR/TIR imagery, applies
a vegetation mask, detects statistical anomalies, and exports the results
as shapefiles.

Usage:
    Edit the paths in the CONFIG section below (or pass them as CLI
    arguments), then run:

        python alteration_mapping.py

Requirements:
    numpy, rasterio, geopandas, shapely
"""

import os
import numpy as np
import rasterio
import geopandas as gpd
from rasterio.mask import mask
from rasterio import features
from shapely.geometry import shape


def clip_raster_by_shp(raster_path, shp_path):
    """
    Crop a raster to a shapefile boundary.

    - Uses GeoPandas (instead of Fiona directly) to avoid the
      "year 0 is out of range" error some shapefiles trigger.
    - Converts background/zero pixels to NaN for clean statistics.
    """
    gdf_bound = gpd.read_file(shp_path)
    shapes = [geom.__geo_interface__ for geom in gdf_bound.geometry]

    with rasterio.open(raster_path) as src:
        out_image, out_transform = mask(src, shapes, crop=True)
        out_meta = src.meta.copy()

        out_image = out_image.astype("float32")
        out_image[out_image == 0] = np.nan

        out_meta.update({
            "height": out_image.shape[1],
            "width": out_image.shape[2],
            "transform": out_transform,
            "dtype": "float32",
            "nodata": np.nan,
        })

    return out_image, out_meta, out_transform


def create_vegetation_mask(vnir_data, threshold=0.2):
    """
    Compute NDVI from the VNIR bands and return a boolean vegetation mask.

    ASTER VNIR band order in this stack: index 1 = Band 2 (Red),
    index 2 = Band 3 (NIR).
    """
    b2 = vnir_data[1].astype(np.float32)  # Red
    b3 = vnir_data[2].astype(np.float32)  # NIR

    denom = b3 + b2
    denom[denom == 0] = 1e-6
    ndvi = (b3 - b2) / denom

    return ndvi > threshold  # True = vegetation, False = soil/rock


def process_alteration(name, data, meta, transform, output_folder, veg_mask=None):
    """
    Compute a band-ratio alteration index, flag statistical anomalies,
    optionally mask out vegetation, and export the result as a shapefile.

    Supports VNIR (3 bands), SWIR (6 bands), and TIR (5 bands) stacks.
    """
    def safe_div(a, b):
        denom = b.copy()
        denom[denom == 0] = 1e-6
        return a / denom

    num_bands = data.shape[0]
    result = None

    # --- SWIR stack (Bands 4-9) -> 6 bands ---
    if num_bands == 6:
        # data[0]=B4, [1]=B5, [2]=B6, [3]=B7, [4]=B8, [5]=B9
        if name == "clay":
            result = safe_div(data[0], data[2])              # B4 / B6
        elif name == "phyllic":
            result = safe_div((data[1] + data[3]), data[2])  # (B5 + B7) / B6
        elif name == "propylitic":
            result = safe_div((data[3] + data[5]), data[4])  # (B7 + B9) / B8

    # --- VNIR stack (Bands 1-3) -> 3 bands ---
    elif num_bands == 3:
        # data[0]=B1, [1]=B2, [2]=B3
        if name == "iron":
            result = safe_div(data[1], data[0])  # B2 / B1

    # --- TIR stack (Bands 10-14) -> 5 bands ---
    elif num_bands == 5:
        # data[0]=B10, [1]=B11, [2]=B12, [3]=B13, [4]=B14
        if name == "silica":
            result = safe_div(data[1], data[0])  # B11 / B10
        elif name == "carbonate":
            result = safe_div(data[3], data[4])  # B13 / B14

    if result is None:
        print(f"Error: No logic defined for '{name}' with {num_bands} bands.")
        return

    # --- Statistical anomaly detection (mean + 2*std threshold) ---
    mean_val = np.nanmean(result)
    std_val = np.nanstd(result)
    threshold = mean_val + (2 * std_val)

    anomaly_mask = (result > threshold).astype(np.uint8)

    # Vegetation removal only applies to SWIR-derived minerals
    if veg_mask is not None and name in ["clay", "phyllic", "propylitic"]:
        anomaly_mask[veg_mask] = 0

    # --- Vectorize anomalies and save as shapefile ---
    vectors = features.shapes(anomaly_mask, mask=(anomaly_mask == 1), transform=transform)
    polygon_list = [
        {"geometry": shape(geom), "properties": {"mineral": name, "index": value}}
        for geom, value in vectors
    ]

    if polygon_list:
        os.makedirs(output_folder, exist_ok=True)
        gdf = gpd.GeoDataFrame(polygon_list, crs=meta["crs"])
        gdf.to_file(os.path.join(output_folder, f"{name}_anomaly.shp"))
        print(f"--- SUCCESS: {name}_anomaly.shp saved.")
    else:
        print(f"--- INFO: No significant {name} anomalies found above threshold ({threshold:.4f}).")


def run_pipeline(vnir_path, swir_path, boundary_shp, output_folder, tir_path):
    """
    Run the full VNIR -> SWIR -> TIR alteration mapping pipeline.
    """
    # 1. VNIR: iron oxide + vegetation mask
    print("Processing VNIR data...")
    data_vnir, meta_vnir, trans_vnir = clip_raster_by_shp(vnir_path, boundary_shp)
    veg_mask = create_vegetation_mask(data_vnir, threshold=0.2)

    process_alteration(
        "iron", data_vnir, meta_vnir, trans_vnir,
        os.path.join(output_folder, "iron"),
    )

    # 2. SWIR: clay / phyllic / propylitic (vegetation-masked)
    print("\nProcessing SWIR data...")
    data_swir, meta_swir, trans_swir = clip_raster_by_shp(swir_path, boundary_shp)

    for alt in ["clay", "phyllic", "propylitic"]:
        process_alteration(
            alt, data_swir, meta_swir, trans_swir,
            os.path.join(output_folder, alt),
            veg_mask=veg_mask,
        )

    print("\n--- All SWIR and VNIR alterations have been processed and organized! ---")

    # 3. TIR: silica / carbonate
    print("\nProcessing TIR data...")
    data_tir, meta_tir, trans_tir = clip_raster_by_shp(tir_path, boundary_shp)

    for alt in ["silica", "carbonate"]:
        process_alteration(
            alt, data_tir, meta_tir, trans_tir,
            os.path.join(output_folder, alt),
            )
    print("\n--- All TIR alterations have been processed and organized! ---")


if __name__ == "__main__":
    # --- CONFIG ---
    # Replace these with your own paths, or wire them up to argparse
    # if you want to pass them from the command line instead.
    CONFIG = {
        "vnir_path": "data/vnir.tif",
        "swir_path": "data/swir.tif",
        "tir_path": "data/thermal_corrected.tif",   # optional
        "boundary_shp": "data/boundary.shp",
        "output_folder": "results",
    }

    run_pipeline(
        vnir_path=CONFIG["vnir_path"],
        swir_path=CONFIG["swir_path"],
        boundary_shp=CONFIG["boundary_shp"],
        output_folder=CONFIG["output_folder"],
        tir_path=CONFIG["tir_path"],
    )
