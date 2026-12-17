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

import numpy as np
import pytest
import xarray as xr

SCRIPT = pathlib.Path(__file__).parents[2] / "scripts" / "add_inventory_political_mask.py"


@pytest.fixture()
def script():
    """The add_inventory_political_mask script as a module."""
    spec = importlib.util.spec_from_file_location("add_inventory_political_mask", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_add_inventory_political_mask_records_the_prior_version(script, monkeypatch):
    monkeypatch.setenv("OPENMETHANE_PRIOR_VERSION", "v9.9.9")
    domain_ds = xr.Dataset(
        data_vars={"land_mask": (("y", "x"), np.ones((2, 3)))},
        attrs={"history": "earlier command"},
    )
    mask = np.array([[1, 0, 1], [0, 1, 0]], dtype=np.int8)

    result = script.add_inventory_political_mask(domain_ds, mask, grid_mapping="lambert_conformal")

    np.testing.assert_array_equal(result["inventory_political_mask"].values, mask)
    assert result["inventory_political_mask"].attrs["openmethane_prior_version"] == "v9.9.9"
