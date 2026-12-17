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
import numpy as np
import pytest
import xarray as xr

from openmethane_prior.lib.grid.grid import Grid
from openmethane_prior.lib.inventory_mask import add_inventory_mask, majority_mask


@pytest.fixture()
def three_cell_grid() -> Grid:
    """Three 100 m cells in a row, in a projected CRS."""
    return Grid(
        dimensions=(3, 1),
        origin_xy=(0.0, 0.0),
        cell_size=(100.0, 100.0),
        proj_params="EPSG:7845",
    )


@pytest.fixture()
def raster_over_two_cells() -> xr.DataArray:
    """A 25 m raster, all zero, covering the first two cells of three_cell_grid.

    Each cell holds 4x4 pixels. y descends, as in a GeoTIFF.
    """
    x = np.arange(12.5, 200.0, 25.0)
    y = np.arange(87.5, 0.0, -25.0)
    return xr.DataArray(
        np.zeros((y.size, x.size), dtype=np.uint8),
        coords={"y": y, "x": x},
        dims=("y", "x"),
    )


@pytest.fixture()
def domain_ds() -> xr.Dataset:
    """A 2x3 domain with only the variables add_inventory_mask touches."""
    return xr.Dataset(
        data_vars={"land_mask": (("y", "x"), np.ones((2, 3)))},
        attrs={"history": "earlier command"},
    )


def test_majority_mask_needs_more_than_half_the_pixels(three_cell_grid, raster_over_two_cells):
    raster = raster_over_two_cells
    # first cell: 9 of its 16 pixels
    raster[0:2, 0:4] = 1
    raster[2, 0] = 1
    # second cell: 8 of its 16 pixels
    raster[0:2, 4:8] = 1
    assert int(raster[:, 0:4].sum()) == 9
    assert int(raster[:, 4:8].sum()) == 8

    mask = majority_mask(raster, three_cell_grid, input_crs=three_cell_grid.projection.crs)

    assert mask[0, 0] == 1.0
    assert mask[0, 1] == 0.0


def test_majority_mask_counts_any_non_zero_value(three_cell_grid, raster_over_two_cells):
    raster = raster_over_two_cells
    raster[:, 0:4] = 7

    mask = majority_mask(raster, three_cell_grid, input_crs=three_cell_grid.projection.crs)

    np.testing.assert_array_equal(mask, [[1.0, 0.0, 0.0]])


def test_majority_mask_is_zero_where_no_pixels(three_cell_grid, raster_over_two_cells):
    raster = raster_over_two_cells
    raster[...] = 1

    mask = majority_mask(raster, three_cell_grid, input_crs=three_cell_grid.projection.crs)

    np.testing.assert_array_equal(mask, [[1.0, 1.0, 0.0]])


def test_add_inventory_mask_adds_the_variable(domain_ds):
    mask = np.array([[1.0, 0.0, 1.0], [0.0, 1.0, 0.0]])
    assert "inventory_mask" not in domain_ds

    result = add_inventory_mask(
        domain_ds, mask, grid_mapping="lambert_conformal", source_name="area.tif"
    )

    np.testing.assert_array_equal(result["inventory_mask"].values, mask)
    assert result["inventory_mask"].dims == ("y", "x")
    assert result["inventory_mask"].attrs["grid_mapping"] == "lambert_conformal"
    assert result["inventory_mask"].attrs["units"] == "1"
    assert "area.tif" in result["inventory_mask"].attrs["comment"]


def test_add_inventory_mask_records_the_prior_version(domain_ds, monkeypatch):
    monkeypatch.setenv("OPENMETHANE_PRIOR_VERSION", "v9.9.9")

    result = add_inventory_mask(
        domain_ds, np.zeros((2, 3)), grid_mapping="lambert_conformal", source_name="area.tif"
    )

    assert result["inventory_mask"].attrs["openmethane_prior_version"] == "v9.9.9"


def test_add_inventory_mask_prepends_history(domain_ds):
    assert domain_ds.attrs["history"] == "earlier command"

    result = add_inventory_mask(
        domain_ds, np.zeros((2, 3)), grid_mapping="lambert_conformal", source_name="area.tif"
    )

    history = result.attrs["history"].split("\n")
    assert len(history) == 2
    assert history[1] == "earlier command"


def test_add_inventory_mask_leaves_the_input_unchanged(domain_ds):
    assert "inventory_mask" not in domain_ds

    add_inventory_mask(
        domain_ds, np.zeros((2, 3)), grid_mapping="lambert_conformal", source_name="area.tif"
    )

    assert "inventory_mask" not in domain_ds
    assert domain_ds.attrs["history"] == "earlier command"
