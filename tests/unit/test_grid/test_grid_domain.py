import logging

import pytest
import xarray as xr

from openmethane_prior.lib.grid.domain import (
    DOMAIN_FORMAT_VERSION,
    Domain,
    log_domain_format_version,
)
from openmethane_prior.lib.grid.grid import Grid

DOMAIN_LOGGER = "openmethane_prior.lib.grid.domain"


def test_domain_grid_mapping():
    domain = Domain(
        dataset=xr.Dataset(
            {
                "lambert_conformal": ((), 0, {"grid_mapping_name": "lambert_conformal_conic"}),
                "land_mask": (("y", "x"), [[1.0]], {"grid_mapping": "lambert_conformal"}),
            }
        ),
        grid=Grid(dimensions=(1, 1), origin_xy=(0, 0), cell_size=(1, 1)),
    )

    result = domain.grid_mapping

    assert result == "lambert_conformal"


def test_domain_grid_mapping_missing():
    # an MCIP domain has no CF grid mapping variable
    domain = Domain(
        dataset=xr.Dataset({"LANDMASK": (("ROW", "COL"), [[1.0]])}),
        grid=Grid(dimensions=(1, 1), origin_xy=(0, 0), cell_size=(1, 1)),
    )

    with pytest.raises(ValueError, match="no CF grid mapping"):
        domain.grid_mapping


def test_log_domain_format_version_newer(caplog):
    domain_ds = xr.Dataset(attrs={"domain_format_version": DOMAIN_FORMAT_VERSION + 1})
    caplog.set_level(logging.DEBUG, logger=DOMAIN_LOGGER)

    log_domain_format_version(domain_ds, "domain.nc")

    assert [r.levelno for r in caplog.records] == [logging.WARNING]
    assert f"domain_format_version {DOMAIN_FORMAT_VERSION + 1}" in caplog.text


def test_log_domain_format_version_older(caplog):
    domain_ds = xr.Dataset(attrs={"domain_format_version": DOMAIN_FORMAT_VERSION - 1})
    caplog.set_level(logging.DEBUG, logger=DOMAIN_LOGGER)

    log_domain_format_version(domain_ds, "domain.nc")

    assert [r.levelno for r in caplog.records] == [logging.DEBUG]
    assert f"domain_format_version {DOMAIN_FORMAT_VERSION - 1}" in caplog.text


def test_log_domain_format_version_missing(caplog):
    domain_ds = xr.Dataset()
    caplog.set_level(logging.DEBUG, logger=DOMAIN_LOGGER)

    log_domain_format_version(domain_ds, "domain.nc")

    assert [r.levelno for r in caplog.records] == [logging.DEBUG]
    assert "has no domain_format_version" in caplog.text


def test_log_domain_format_version_current(caplog):
    domain_ds = xr.Dataset(attrs={"domain_format_version": DOMAIN_FORMAT_VERSION})
    caplog.set_level(logging.DEBUG, logger=DOMAIN_LOGGER)

    log_domain_format_version(domain_ds, "domain.nc")

    assert caplog.records == []


def test_log_domain_format_version_unrecognised(caplog):
    domain_ds = xr.Dataset(attrs={"domain_format_version": "1.1"})
    caplog.set_level(logging.DEBUG, logger=DOMAIN_LOGGER)

    log_domain_format_version(domain_ds, "domain.nc")

    assert [r.levelno for r in caplog.records] == [logging.WARNING]
    assert "unrecognised domain_format_version '1.1'" in caplog.text
