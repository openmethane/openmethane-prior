#
# Copyright 2026 The Superpower Institute Ltd.
#
# This file is part of OpenMethane.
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
import json

import restapi  # https://github.com/Bolton-and-Menk-GIS/restapi

from openmethane_prior.lib import ConfiguredDataSource, DataSource
from openmethane_prior.lib.data_manager.parsers import parse_geo

from .esri_types import map_esri_date_to_str

# Service endpoints are listed at
# https://www.nopta.gov.au/maps-and-public-data/spatial-data
NOPTA_ARCGIS_URL = "https://gis.spatial.nopta.gov.au/gis/rest/services"

offshore_area_state_mapping = {
    "Western Australia": "WA",
    "Victoria": "VIC",
    "Northern Territory": "NT",
    "Queensland": "QLD",
    "South Australia": "SA",
    "Tasmania": "TAS",
    "New South Wales": "NSW",
    "ACT": "ACT",
    # https://www.infrastructure.gov.au/territories-regions/territories/ashmore-and-cartier-islands
    "Territory of Ashmore and Cartier Islands": "NT",
    "Outside of Australia": None,
    "UNK": None,
}


def map_offshore_area_to_state(offshore_area: str) -> str | None:
    if offshore_area in offshore_area_state_mapping:
        return offshore_area_state_mapping[offshore_area]
    return None


def fetch_nopta_titles(data_source: ConfiguredDataSource):
    titles_layer = restapi.MapService(url=data_source.url).layer("Titles and Permits")

    layer_features = titles_layer.query(
        # where="Type in ('Petroleum','Mineral or Coal') AND Purpose in ('Development','Appraisal', 'Exploration')",
        # descriptions of available fields
        # https://www.nopta.gov.au/sites/default/files/migrated/_documents/maps-and-public-data/DataDescription_OffshorePetroleumTitles.docx
        fields=[
            "OBJECTID",
            "Title",
            "RelTitle",
            "TitleType",
            "ExpiryDate",
            "GrantDate",
            "LastReDate",
            "NumberOfRenewals",
            "EndDate",
            "Status",
            "FieldName",
            "BasinName",
            "SubBasin",
            "OffShoreAr",
            "TitleHold",
            "NoOfBlocks",
            "AreaKM2",
            "NEATS_Links",
        ],
        exceed_limit=True,
    )

    for feature in layer_features["features"]:
        # convert esriFieldTypeDate to RFC3339 date
        for feature_key in feature["properties"]:
            if feature_key.endswith("Date"):
                feature["properties"][feature_key] = map_esri_date_to_str(
                    feature["properties"][feature_key]
                )

    with open(data_source.asset_path, "w") as asset_file:
        json.dump(layer_features.json, asset_file)
        return data_source.asset_path


def parse_nopta_titles(data_source: ConfiguredDataSource):
    df = parse_geo(data_source=data_source)

    df["state"] = df["OffShoreAr"].map(map_offshore_area_to_state)

    return df


# Locations of all offshore petroleum and gas titles (licenses) administered
# by the National Offshore Petroleum Titles Administrator (NOPTA), via the
# National Electronic Approvals Tracking System (NEATS).
# Source: https://www.nopta.gov.au/maps-and-public-data/spatial-data
nopta_titles_data_source = DataSource(
    name="NOPTA-titles",
    file_path="NOPTA-titles.geojson",
    url=f"{NOPTA_ARCGIS_URL}/Public/Titles_and_Permits/MapServer",
    fetch=fetch_nopta_titles,
    parse=parse_nopta_titles,
)


def fetch_nopta_wells(data_source: ConfiguredDataSource):
    wells_layer = restapi.MapService(url=data_source.url).layer("Wells")

    layer_features = wells_layer.query(
        where="Type in ('Petroleum','Mineral or Coal') AND Purpose in ('Development','Appraisal', 'Exploration')",
        # descriptions of available fields
        # https://www.nopta.gov.au/sites/default/files/migrated/_documents/maps-and-public-data/DataDescription_OffshorePetroleumWells.docx
        fields=[
            "WellName",
            "OffshoreArea",
            "Jurisdiction",
            "TitleNumber",
            "Type",
            "Purpose",
            # Date when the rig finished drilling and was moved off the site,
            # we can use this as a guess for when emissions may have started
            # if no other info is available.
            "RigReleaseDate",
        ],
        exceed_limit=True,
    )

    for feature in layer_features["features"]:
        # convert esriFieldTypeDate to RFC3339 date
        feature["properties"]["RigReleaseDate"] = map_esri_date_to_str(
            feature["properties"]["RigReleaseDate"]
        )

    with open(data_source.asset_path, "w") as asset_file:
        json.dump(layer_features.json, asset_file)
        return data_source.asset_path


def parse_nopta_wells(data_source: ConfiguredDataSource):
    wells_df = parse_geo(data_source=data_source)

    # NOPIMS dataset may record multiple boreholes for a single well, all
    # with identical WellName and location. This will remove duplicate rows
    # so that only a single location is present for each well, keeping the
    # earliest "RigReleaseDate" when the first bore was drilled at the well.
    wells_df = wells_df.sort_values(by="RigReleaseDate")
    wells_df.drop_duplicates(subset="WellName", keep="first", inplace=True)

    wells_df["state"] = wells_df["OffshoreArea"].map(map_offshore_area_to_state)

    # 3D points provided by NOPIMS are unnecessary for our purposes
    wells_df["geometry"] = wells_df["geometry"].force_2d()

    return wells_df


# Locations of all wells administered by the National Offshore Petroleum
# Titles Administrator (NOPTA), via the National Offshore Petroleum Information
# Management Systems (NOPIMS).
# Source: https://www.nopta.gov.au/maps-and-public-data/spatial-data
nopta_wells_data_source = DataSource(
    name="NOPTA-wells",
    file_path="NOPTA-wells.geojson",
    url=f"{NOPTA_ARCGIS_URL}/Public/Wells/MapServer",
    fetch=fetch_nopta_wells,
    parse=parse_nopta_wells,
)
