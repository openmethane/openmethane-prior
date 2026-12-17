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
import importlib.util
import pathlib

import netCDF4
import numpy as np
import pyproj
import pytest
import rioxarray  # noqa: F401, registers the .rio accessor
import xarray as xr
from click.testing import CliRunner

from openmethane_prior.lib.grid.grid import Grid

SCRIPT = pathlib.Path(__file__).parents[2] / "scripts" / "add_inventory_mask.py"
CRS = "EPSG:7845"


@pytest.fixture()
def add_inventory_mask_command():
    """The script's click command."""
    spec = importlib.util.spec_from_file_location("add_inventory_mask", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.main


@pytest.fixture()
def grid() -> Grid:
    """Four 1 km cells by two, in a projected CRS."""
    return Grid(
        dimensions=(4, 2),
        origin_xy=(0.0, -3_000_000.0),
        cell_size=(1000.0, 1000.0),
        proj_params=CRS,
    )


@pytest.fixture()
def domain_file(tmp_path, grid) -> pathlib.Path:
    """A CF-convention domain on `grid`, without an inventory_mask."""
    x = grid.cell_coords_x()
    y = grid.cell_coords_y()
    bounds_x = grid.cell_bounds_x()
    bounds_y = grid.cell_bounds_y()
    domain_ds = xr.Dataset(
        coords={"x": ("x", x, {"bounds": "x_bounds"}), "y": ("y", y, {"bounds": "y_bounds"})},
        data_vars={
            "x_bounds": (("x", "bnds"), np.column_stack([bounds_x[:-1], bounds_x[1:]])),
            "y_bounds": (("y", "bnds"), np.column_stack([bounds_y[:-1], bounds_y[1:]])),
            "land_mask": (("y", "x"), np.ones(grid.shape), {"grid_mapping": "crs"}),
            "cell_name": (
                ("y", "x"),
                np.array([[f"t.{i}.{j}" for i in range(4)] for j in range(2)], dtype=object),
            ),
            "crs": ((), 0, pyproj.CRS(CRS).to_cf()),
        },
        attrs={
            "XCELL": 1000.0,
            "YCELL": 1000.0,
            "Conventions": "CF-1.12",
            "history": "created for a test",
        },
    )
    path = tmp_path / "domain.test.nc"
    domain_ds.to_netcdf(path)
    return path


@pytest.fixture()
def geotiff_file(tmp_path, grid) -> pathlib.Path:
    """A 250 m GeoTIFF over `grid`: non-zero over its two western columns."""
    x = np.arange(125.0, 4000.0, 250.0)
    y = np.arange(-3_000_000.0 + 2000.0 - 125.0, -3_000_000.0, -250.0)
    values = np.zeros((y.size, x.size), dtype=np.uint8)
    values[:, x < 2000.0] = 3
    raster = xr.DataArray(values, coords={"y": y, "x": x}, dims=("y", "x"))
    path = tmp_path / "area.tif"
    raster.rio.write_crs(CRS).rio.to_raster(path)
    return path


@pytest.fixture()
def empty_geotiff_file(tmp_path, grid) -> pathlib.Path:
    """A 250 m GeoTIFF over `grid` with no non-zero pixels."""
    x = np.arange(125.0, 4000.0, 250.0)
    y = np.arange(-3_000_000.0 + 2000.0 - 125.0, -3_000_000.0, -250.0)
    raster = xr.DataArray(
        np.zeros((y.size, x.size), dtype=np.uint8), coords={"y": y, "x": x}, dims=("y", "x")
    )
    path = tmp_path / "empty.tif"
    raster.rio.write_crs(CRS).rio.to_raster(path)
    return path


def test_adds_inventory_mask(
    add_inventory_mask_command, domain_file, geotiff_file, tmp_path, monkeypatch
):
    monkeypatch.setenv("OPENMETHANE_PRIOR_VERSION", "v9.9.9")
    output_file = tmp_path / "output" / "domain.test.nc"

    result = CliRunner().invoke(
        add_inventory_mask_command,
        [
            "--domain",
            str(domain_file),
            "--inventory-geotiff",
            str(geotiff_file),
            "--output",
            str(output_file),
        ],
    )

    assert result.exit_code == 0, result.output
    with xr.open_dataset(output_file) as output_ds, xr.open_dataset(domain_file) as domain_ds:
        np.testing.assert_array_equal(
            output_ds["inventory_mask"].values, [[1.0, 1.0, 0.0, 0.0], [1.0, 1.0, 0.0, 0.0]]
        )
        assert output_ds["inventory_mask"].attrs["grid_mapping"] == "crs"
        xr.testing.assert_identical(output_ds["land_mask"], domain_ds["land_mask"])
        xr.testing.assert_identical(output_ds["cell_name"], domain_ds["cell_name"])
        assert output_ds.attrs["history"].endswith("\ncreated for a test")
        assert output_ds.attrs["openmethane_prior_version"] == "v9.9.9"
        assert output_ds["inventory_mask"].attrs["openmethane_prior_version"] == "v9.9.9"
    with netCDF4.Dataset(output_file) as output_nc:
        assert output_nc["cell_name"].filters()["zlib"]


def test_refuses_a_domain_with_inventory_mask(
    add_inventory_mask_command, domain_file, geotiff_file, tmp_path
):
    with xr.open_dataset(domain_file) as domain_ds:
        masked_ds = domain_ds.load()
    masked_ds["inventory_mask"] = masked_ds["land_mask"]
    masked_file = tmp_path / "masked.nc"
    masked_ds.to_netcdf(masked_file)
    output_file = tmp_path / "output.nc"

    result = CliRunner().invoke(
        add_inventory_mask_command,
        [
            "--domain",
            str(masked_file),
            "--inventory-geotiff",
            str(geotiff_file),
            "--output",
            str(output_file),
        ],
    )

    assert result.exit_code != 0
    assert "already has inventory_mask" in result.output
    assert not output_file.exists()


def test_refuses_to_overwrite_the_domain(add_inventory_mask_command, domain_file, geotiff_file):
    original = domain_file.read_bytes()

    result = CliRunner().invoke(
        add_inventory_mask_command,
        [
            "--domain",
            str(domain_file),
            "--inventory-geotiff",
            str(geotiff_file),
            "--output",
            str(domain_file),
        ],
    )

    assert result.exit_code != 0
    assert "--output must differ from --domain" in result.output
    assert domain_file.read_bytes() == original


def test_refuses_an_empty_mask(
    add_inventory_mask_command, domain_file, empty_geotiff_file, tmp_path
):
    output_file = tmp_path / "output.nc"

    result = CliRunner().invoke(
        add_inventory_mask_command,
        [
            "--domain",
            str(domain_file),
            "--inventory-geotiff",
            str(empty_geotiff_file),
            "--output",
            str(output_file),
        ],
    )

    assert result.exit_code != 0
    assert "No cells of" in result.output
    assert not output_file.exists()
