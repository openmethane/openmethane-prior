#!/usr/bin/env python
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

"""
Add an `inventory_mask` variable to an existing domain file.

The mask marks the grid cells the national inventory covers: those more than
half covered by non-zero pixels of a GeoTIFF of the inventory's area. The
aust10km inventory domain's mask is built from the 2020-21 Land Use of
Australia raster, NLUM_v7_250_ALUMV8_2020_21_alb.tif, which the prior's
landuse-map DataSource downloads. The prior reads the mask only from the
inventory domain, which the AU-inventory-domain DataSource downloads.
"""

import pathlib

import click

from openmethane_prior.lib import logger
from openmethane_prior.lib.grid.domain import Domain
from openmethane_prior.lib.inventory_mask import (
    INVENTORY_MASK_VARIABLE,
    add_inventory_mask,
    inventory_mask_from_geotiff,
)

logger = logger.get_logger(__name__)


@click.command(name="add_inventory_mask")
@click.option(
    "--domain",
    "domain_file",
    type=click.Path(exists=True, dir_okay=False, path_type=pathlib.Path),
    required=True,
    help="Domain file to add the mask to",
)
@click.option(
    "--inventory-geotiff",
    "geotiff_file",
    type=click.Path(exists=True, dir_okay=False, path_type=pathlib.Path),
    required=True,
    help="GeoTIFF whose non-zero pixels are inside the inventory's area",
)
@click.option(
    "--output",
    "output_file",
    type=click.Path(dir_okay=False, path_type=pathlib.Path),
    required=True,
    help="Path to write the updated domain file to. Must differ from --domain",
)
def main(domain_file: pathlib.Path, geotiff_file: pathlib.Path, output_file: pathlib.Path):
    """Add an inventory_mask variable to an existing domain file."""
    # samefile also catches a hard link to the domain
    if output_file.exists() and output_file.samefile(domain_file):
        raise click.BadParameter("--output must differ from --domain")

    domain = Domain.from_file(domain_file)
    if INVENTORY_MASK_VARIABLE in domain.dataset:
        raise click.ClickException(f"{domain_file} already has {INVENTORY_MASK_VARIABLE}")

    # check before the slow mask build that the mask can be written in the
    # same layout as land_mask
    land_mask = domain.dataset.get("land_mask")
    if land_mask is None or land_mask.dims != ("y", "x") or "grid_mapping" not in land_mask.attrs:
        raise click.ClickException(
            f"{domain_file} is not a CF-convention domain: expected a land_mask variable "
            "with (y, x) dimensions and a grid_mapping attribute"
        )

    logger.info(f"Building {INVENTORY_MASK_VARIABLE} from {geotiff_file}")
    mask = inventory_mask_from_geotiff(geotiff_file, domain.grid)
    logger.info(f"{int(mask.sum())} of {mask.size} cells are inside the inventory's area")

    # an empty mask would zero every inventory sector of a prior using this
    # domain; it means the GeoTIFF doesn't cover the domain
    if not mask.any():
        raise click.ClickException(
            f"No cells of {domain_file} are more than half covered by {geotiff_file}"
        )

    with domain.dataset as source_ds:
        domain_ds = add_inventory_mask(
            domain_ds=source_ds.load(),
            mask=mask,
            grid_mapping=land_mask.attrs["grid_mapping"],
            source_name=geotiff_file.name,
        )

    logger.info(f"Writing domain to {output_file}")
    output_file.parent.mkdir(parents=True, exist_ok=True)
    # xarray doesn't carry over compression for variable-length strings, so
    # cell_name would be written uncompressed and add about 3 MB to aust10km
    encoding = {}
    if "cell_name" in domain_ds:
        encoding["cell_name"] = {"zlib": True, "complevel": 4, "shuffle": True}
    domain_ds.to_netcdf(output_file, encoding=encoding)


if __name__ == "__main__":
    main()
