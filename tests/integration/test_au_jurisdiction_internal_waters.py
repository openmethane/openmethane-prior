import geopandas as gpd
import pytest

from openmethane_prior.data_sources.au_shapes import (
    amb2020_offshore_areas_data_source,
    amb2020_territorial_sea_data_source,
    au_jurisdiction_geometry,
    au_shapes_states_data_source,
)

# guards rarely changed code, and fetches AMB2020 inputs the other tests don't use
pytestmark = pytest.mark.long_running


def test_jurisdiction_includes_internal_waters(config, input_files, data_manager):
    # points whose surrounding area is internal waters, landward of the
    # territorial sea baseline, so they are only inside the jurisdiction if
    # the territorial sea polygons are filled in
    internal_waters = {
        "Spencer Gulf": (137.15, -34.2),
        "Gulf St Vincent": (138.2, -35.0),
        "Port Phillip Bay": (144.9, -38.1),
        "Moreton Bay": (153.25, -27.3),
        "Exmouth Gulf": (114.3, -22.2),
    }
    points = gpd.GeoSeries(
        gpd.points_from_xy(*zip(*internal_waters.values())),
        index=list(internal_waters),
        crs="EPSG:4326",
    ).to_crs(config.crs)

    jurisdiction = au_jurisdiction_geometry(
        states=data_manager.get_asset(au_shapes_states_data_source).data,
        territorial_sea=data_manager.get_asset(amb2020_territorial_sea_data_source).data,
        offshore_areas=data_manager.get_asset(amb2020_offshore_areas_data_source).data,
    )

    outside = [name for name, point in points.items() if not jurisdiction.contains(point)]
    assert outside == []
