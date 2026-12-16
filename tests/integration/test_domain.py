import numpy as np

from openmethane_prior.lib.utils import list_cf_grid_mappings


def test_domain_attributes(input_domain):
    # attributes the prior reads, which every domain format provides; others,
    # such as domain_index, were removed in domain_format_version 1
    assert input_domain.attrs["Conventions"] == "CF-1.12"
    assert isinstance(input_domain.attrs["domain_name"], str)
    assert isinstance(input_domain.attrs["domain_version"], str)
    assert isinstance(input_domain.attrs["domain_slug"], str)
    assert isinstance(input_domain.attrs["title"], str)
    assert isinstance(input_domain.attrs["history"], str)

    for name in ("DX", "DY", "XCELL", "YCELL"):
        assert np.issubdtype(type(input_domain.attrs[name]), np.floating)
        assert input_domain.attrs[name] > 0


def test_domain_variables(input_domain):
    assert len(list_cf_grid_mappings(input_domain)) == 1
    for name in ("lat", "lon", "x_bounds", "y_bounds", "land_mask"):
        assert name in input_domain
    assert input_domain["land_mask"].dims == ("y", "x")
