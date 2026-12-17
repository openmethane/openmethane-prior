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
import xarray as xr

from openmethane_prior.lib.grid.domain import write_domain_dataset


def test_records_the_prior_version(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENMETHANE_PRIOR_VERSION", "v9.9.9")
    output_file = tmp_path / "output" / "domain.test.nc"
    domain_ds = xr.Dataset(
        data_vars={"land_mask": (("y", "x"), np.ones((2, 2), dtype=np.int8))},
        attrs={"history": "created for a test"},
    )
    assert "openmethane_prior_version" not in domain_ds.attrs

    write_domain_dataset(domain_ds, output_file)

    with xr.open_dataset(output_file) as output_ds:
        assert output_ds.attrs["openmethane_prior_version"] == "v9.9.9"
        assert output_ds.attrs["history"] == "created for a test"
    assert "openmethane_prior_version" not in domain_ds.attrs
