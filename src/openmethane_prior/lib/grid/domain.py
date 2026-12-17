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
import pathlib
from typing import Self

import attrs
import pyproj
import xarray as xr

from openmethane_prior.lib import logger
from openmethane_prior.lib.utils import get_version, list_cf_grid_mappings

from .create_grid import create_grid_from_dataset
from .grid import Grid

logger = logger.get_logger(__name__)

DOMAIN_FORMAT_VERSION = 1
"""The newest domain_format_version this version of the prior knows.

The prior checks for the variables it needs rather than relying on the version,
so files of other versions are read, and the version is only logged."""


@attrs.frozen
class Domain:
    """A parsed domain: the underlying xarray Dataset and its Grid."""

    dataset: xr.Dataset
    grid: Grid

    @property
    def projection(self) -> pyproj.Proj:
        return self.grid.projection

    @property
    def crs(self) -> pyproj.CRS:
        return self.grid.projection.crs

    @property
    def grid_mapping(self) -> str:
        """Name of the variable holding the domain's CF grid mapping.

        Raises
        ------
        ValueError
            If the domain has no grid mapping variable, as in a domain made by MCIP.
        """
        grid_mappings = list_cf_grid_mappings(self.dataset)
        if not grid_mappings:
            raise ValueError("domain has no CF grid mapping variable")
        return grid_mappings[0]

    @classmethod
    def from_file(cls, file_path: str | pathlib.Path) -> Self:
        """Open a domain NetCDF and build a Domain."""
        domain_ds = xr.open_dataset(file_path)
        log_domain_format_version(domain_ds, file_path)
        grid = create_grid_from_dataset(domain_ds)
        return cls(dataset=domain_ds, grid=grid)


def log_domain_format_version(domain_ds: xr.Dataset, file_path: str | pathlib.Path) -> None:
    """Log the domain's domain_format_version against the one the prior knows.

    A newer version is a warning, because a failure reading it is most likely
    caused by a format change. An older or missing one is only logged for
    debugging.
    """
    raw_version = domain_ds.attrs.get("domain_format_version")
    if raw_version is None:
        logger.debug(f"{file_path} has no domain_format_version")
        return
    try:
        version = int(raw_version)
    except (TypeError, ValueError):
        logger.warning(f"{file_path} has an unrecognised domain_format_version {raw_version!r}")
        return
    if version > DOMAIN_FORMAT_VERSION:
        logger.warning(
            f"{file_path} has domain_format_version {version}, newer than "
            f"{DOMAIN_FORMAT_VERSION}, the newest this version of openmethane-prior knows. "
            "If reading it fails, a change in the domain format is the likely cause."
        )
    elif version < DOMAIN_FORMAT_VERSION:
        logger.debug(
            f"{file_path} has domain_format_version {version}, older than "
            f"{DOMAIN_FORMAT_VERSION}"
        )


def write_domain_dataset(domain_ds: xr.Dataset, file_path: pathlib.Path) -> None:
    """Write a domain dataset to NetCDF, creating the parent directory.

    Records the prior's version as `openmethane_prior_version`. `domain_ds`
    isn't modified.

    xarray doesn't carry over compression for variable-length strings, so
    cell_name would be written uncompressed, adding about 3 MB to aust10km.
    """
    domain_ds = domain_ds.copy()
    domain_ds.attrs["openmethane_prior_version"] = get_version()

    file_path.parent.mkdir(parents=True, exist_ok=True)
    encoding = {}
    if "cell_name" in domain_ds:
        encoding["cell_name"] = {"zlib": True, "complevel": 4, "shuffle": True}
    domain_ds.to_netcdf(file_path, encoding=encoding)
