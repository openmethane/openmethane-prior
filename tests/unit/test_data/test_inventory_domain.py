import pathlib

import pytest
import xarray as xr

from openmethane_prior.data_sources.inventory.data import parse_domain
from openmethane_prior.lib import ConfiguredDataSource, Domain
from openmethane_prior.lib.grid.grid import Grid


@pytest.fixture()
def inventory_domain_source() -> ConfiguredDataSource:
    return ConfiguredDataSource(
        name="AU-inventory-domain",
        url="https://example.com/domains/aust10km/v1/domain.aust10km.nc",
        asset_path=pathlib.Path("inputs/domain.aust10km.nc"),
        source_fetch=None,
        source_parse=parse_domain,
        data_path=pathlib.Path("inputs"),
        prior_config=None,
        data_assets=[],
    )


def test_parse_domain(mocker, inventory_domain_source):
    domain = Domain(
        dataset=xr.Dataset({"inventory_mask": (("y", "x"), [[1.0]])}),
        grid=Grid(dimensions=(1, 1), origin_xy=(0, 0), cell_size=(1, 1)),
    )
    mocker.patch.object(Domain, "from_file", return_value=domain)

    result = parse_domain(inventory_domain_source)

    assert result is domain


def test_parse_domain_missing_inventory_mask(mocker, inventory_domain_source):
    domain = Domain(
        dataset=xr.Dataset({"land_mask": (("y", "x"), [[1.0]])}),
        grid=Grid(dimensions=(1, 1), origin_xy=(0, 0), cell_size=(1, 1)),
    )
    mocker.patch.object(Domain, "from_file", return_value=domain)

    with pytest.raises(ValueError) as excinfo:
        parse_domain(inventory_domain_source)

    message = str(excinfo.value)
    assert "missing inventory_mask" in message
    assert "inputs/domain.aust10km.nc" in message
    assert "delete it" in message
