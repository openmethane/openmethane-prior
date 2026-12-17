#
# Copyright 2026 The Superpower Institute Ltd.
#
# This file is part of Open Methane.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#
"""The `inventory_mask` of a domain: cells the national inventory covers."""

import pathlib

import numpy as np
import pyproj
import rioxarray as rxr
import xarray as xr

from openmethane_prior.lib.grid.grid import Grid
from openmethane_prior.lib.raster import remap_raster
from openmethane_prior.lib.utils import get_timestamped_command, get_version

INVENTORY_MASK_VARIABLE = "inventory_mask"

# a cell is inside when more than this fraction of its pixels are
COVERED_FRACTION = 0.5


def majority_mask(raster: xr.DataArray, grid: Grid, input_crs: pyproj.CRS) -> np.ndarray:
    """Mark the grid cells where more than half the raster's pixels are non-zero.

    A pixel belongs to the cell containing its centre. Cells with no pixels
    are 0.

    Parameters
    ----------
    raster
        A 2D raster with ``x`` and ``y`` coordinates in ``input_crs``. Any
        non-zero value counts as covered.
    grid
        The grid to build the mask on
    input_crs
        The raster's coordinate reference system

    Returns
    -------
        An array of 1.0 and 0.0 in the grid's (y, x) shape
    """
    # uint8 keeps a continental 250 m raster small: remap_raster sums into
    # float64 whatever the input type
    covered = raster.copy(data=(raster.to_numpy() != 0).astype(np.uint8))
    pixels = raster.copy(data=np.ones(raster.shape, dtype=np.uint8))

    covered_count = remap_raster(covered, grid, input_crs=input_crs)
    pixel_count = remap_raster(pixels, grid, input_crs=input_crs)

    fraction = np.zeros(grid.shape)
    has_pixels = pixel_count > 0
    fraction[has_pixels] = covered_count[has_pixels] / pixel_count[has_pixels]
    return np.where(fraction > COVERED_FRACTION, 1.0, 0.0)


def inventory_mask_from_geotiff(geotiff_file: pathlib.Path, grid: Grid) -> np.ndarray:
    """Build an inventory mask from a single-band GeoTIFF of the inventory's area.

    Non-zero pixels are inside the area; see `majority_mask`.
    """
    # not masked: masking converts to float, which a continental raster can't
    # afford. A nodata value other than 0 would count as covered
    raster = rxr.open_rasterio(geotiff_file).squeeze("band", drop=True)
    return majority_mask(raster, grid, input_crs=raster.rio.crs)


def add_inventory_mask(
    domain_ds: xr.Dataset,
    mask: np.ndarray,
    grid_mapping: str,
    source_name: str,
) -> xr.Dataset:
    """Return a copy of the domain with ``mask`` added as ``inventory_mask``.

    Parameters
    ----------
    domain_ds
        The domain, which is not modified
    mask
        The mask, in the domain's (y, x) shape
    grid_mapping
        The name of the domain's grid mapping variable
    source_name
        The file the mask was built from, recorded in the variable's comment
    """
    domain_ds = domain_ds.copy()
    domain_ds[INVENTORY_MASK_VARIABLE] = xr.DataArray(
        dims=("y", "x"),
        data=mask,
        attrs={
            "units": "1",
            "long_name": "mask for inventories over domain",
            "grid_mapping": grid_mapping,
            "comment": f"1 where more than half the cell is non-zero in {source_name}",
            "openmethane_prior_version": get_version(),
        },
    )
    history = domain_ds.attrs.get("history", "")
    domain_ds.attrs["history"] = f"{get_timestamped_command()}\n{history}".strip()
    return domain_ds
