ASTER Alteration Mapping Pipeline

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A Python pipeline for mapping hydrothermal alteration zones (iron oxide, clay, phyllic, propylitic, silica, carbonate) from ASTER VNIR/SWIR/TIR imagery using band-ratio indices and NDVI-based vegetation masking.

---

## 📌 Features

* **Multi-Spectrum Support:** Processes VNIR, SWIR, and TIR bands to extract comprehensive mineral alteration signatures.
* **Vegetation Masking:** Automatically computes NDVI to filter out vegetation interference from SWIR-derived minerals.
* **Statistical Anomaly Detection:** Pinpoints highly concentrated mineral zones using data-driven statistical thresholding.
* **GIS-Ready Output:** Automatically vectorizes detected anomalies and exports them directly into shapefiles (`.shp`).

---
## 📋 Data Preprocessing Requirements

Before running the pipeline, ASTER raw bands must be preprocessed and grouped into separate spatial stacks using remote sensing software (e.g., **ENVI** or **ArcMap**):

1. **Atmospheric Correction:** Apply appropriate atmospheric correction (such as FLAASH or QUAC in ENVI) to convert radiance to surface reflectance (essential for SWIR and VNIR indices).
2. **Layer Stacking:** Export the preprocessed bands as separate multi-band raster stacks (`.tif` format):
   * **VNIR Stack (3 Bands):** Must contain Band 1, Band 2, and Band 3 (in order).
   * **SWIR Stack (6 Bands):** Must contain Band 4, Band 5, Band 6, Band 7, Band 8, and Band 9 (in order).
   * **TIR Stack (5 Bands):** Must contain Band 10, Band 11, Band 12, Band 13, and Band 14 (in order).


## 🛠️ Band Ratios & Methodology

The pipeline uses well-established geological band ratios to detect various alteration minerals:

| Alteration Type | Spectrum | Formula / Band Ratio | Target Minerals |
| :--- | :---: | :---: | :--- |
| **Iron Oxide** | VNIR | Band 2 / Band 1 | Hematite, Goethite, Jarosite |
| **Clay (Argillic)** | SWIR | Band 4 / Band 6 | Kaolinite, Alunite |
| **Phyllic** | SWIR | (Band 5 + Band 7) / Band 6 | Illite, Sericite |
| **Propylitic** | SWIR | (Band 7 + Band 9) / Band 8 | Chlorite, Epidote, Calcite |
| **Silica** | TIR | Band 11 / Band 10 | Quartz |
| **Carbonate** | TIR | Band 13 / Band 14 | Calcite, Dolomite |

### 🌿 Vegetation Masking (NDVI)
To avoid false positives from vegetation (which exhibits similar absorption features in some SWIR bands), an NDVI mask is computed:

> **NDVI Formula:** > (Band 3 - Band 2) / (Band 3 + Band 2)

Pixels where **NDVI > 0.2** are automatically masked out of the SWIR mineral calculations.

---

## ⚙️ Installation

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/kianksh/aster-alteration-mapping.git](https://github.com/kianksh/aster-alteration-mapping.git)
   cd aster-alteration-mapping
Install the dependencies:Make sure you have GIS-friendly libraries configured. Install them via requirements.txt:Bashpip install -r requirements.txt

🚀 UsagePlace your cropped/aligned ASTER stacks (VNIR, SWIR, and TIR) and your study area boundary shapefile inside the data/ folder.Open alteration_mapping.py and adjust the paths in the CONFIG dictionary if necessary:PythonCONFIG = {
    "vnir_path": "data/vnir.tif",
    "swir_path": "data/swir.tif",
    "tir_path": "data/thermal_corrected.tif",
    "boundary_shp": "data/boundary.shp",
    "output_folder": "results",
}
Run the pipeline:Bashpython alteration_mapping.py
## ⚠️ Limitations

While this pipeline offers an automated workflow, please be aware of the following constraints:

* **ASTER-Specific Band Structure:** The band-ratio formulas are specifically designed and hardcoded for the spectral configuration of the ASTER sensor. They are **not directly generalizable** to other satellites (like Landsat 8/9 or Sentinel-2) without adjusting the band indices and formulas.
* **Static Anomaly Thresholding:** Anomaly detection relies on a rigid, static statistical threshold of:  
  `Threshold = Mean + (2 * Standard Deviation)`  
  This statistical rule does not adaptively account for localized geological variations, complex terrains, or differing lithologies.

📄 License
This project is licensed under the MIT License - see the LICENSE file for details.
