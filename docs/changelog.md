# Changelog

Versions follow [Semantic Versioning](https://semver.org/) (`<major>.<minor>.<patch>`).

Backward incompatible (breaking) changes will only be introduced in major versions
with advance notice in the **Deprecations** section of releases.


<!--
You should *NOT* be adding new changelog entries to this file, this
file is managed by towncrier. See changelog/README.md.

You *may* edit previous changelogs to fix problems like typo corrections or such.
To add a new changelog entry, please see
https://pip.pypa.io/en/latest/development/contributing/#news-entries,
noting that we use the `changelog` directory instead of news, md instead
of rst and use slightly different categories.
-->

<!-- towncrier release notes start -->

## openmethane-prior v1.9.1 (2026-12-17)

### 🎉 Improvements

- Domain files written by the prior's scripts now record the prior's version in an `openmethane_prior_version` attribute, and `inventory_mask` and `inventory_political_mask` each record the version that added them. ([#276](https://github.com/openmethane/openmethane-prior/pull/276))

### 🐛 Bug Fixes

- Fixed a local `DOMAIN_FILE` being replaced by an older file of the same name in the inputs directory. A local domain is now read where it is, by every part of a run, and is no longer hard linked into the inputs directory, which also failed when the two were on different filesystems, such as two Docker mounts. A `DOMAIN_FILE` path that doesn't exist now stops the run instead of falling back to a file of the same name in the inputs directory. A `DOMAIN_FILE` URL is still downloaded to the inputs directory once, and reused after that. ([#275](https://github.com/openmethane/openmethane-prior/pull/275))


## openmethane-prior v1.9.0 (2026-12-17)

### ⚠️ Breaking Changes

- Removed `scripts/create_prior_domain.py` and `scripts/create_subset_domain.py`. New domains are created with Open Methane's `create-domain`; domain files made with these scripts can still be read, and the scripts remain available in earlier releases. ([#273](https://github.com/openmethane/openmethane-prior/pull/273))

### 🆕 Features

- Added `scripts/add_inventory_political_mask.py`, which adds an `inventory_political_mask` variable to a domain file. It marks every cell with any area inside the Australian jurisdiction covered by the national inventory, including internal waters, territorial sea and offshore petroleum areas. See [docs/inventory-political-mask.md](inventory-political-mask.md). ([#227](https://github.com/openmethane/openmethane-prior/pull/227))
- Added `scripts/add_inventory_mask.py`, which adds an `inventory_mask` to an existing domain file, such as one made by Open Methane's `create-domain`. The mask marks the cells more than half covered by non-zero pixels of a GeoTIFF of the inventory's area, such as the 2020–21 Land Use of Australia raster.

  Note: built from the 2020–21 raster, the mask differs from the previous `inventory_mask` on the aust10km domain in 83 cells, almost all on the coast. It leaves out 82 of the previous mask's 74,459 cells and adds 1. ([#271](https://github.com/openmethane/openmethane-prior/pull/271))

### 🎉 Improvements

- Added support for domain files in Open Methane's new domain format (`domain_format_version` 1), as made by `create-domain`, alongside older domain files. The prior checked for the variables it needed rather than the format version: a version newer than it knew was logged as a warning, and an older or missing one at `DEBUG`. An inventory domain missing `inventory_mask` gave an error asking for the cached copy to be deleted, so the current file was downloaded.

  Lambert conformal grids which differed only in their latitude of origin, such as au-test and aust10km, were regridded with the faster aligned method. This applied to the published au-test as well as to new-format domains, and gave the same cells as before. ([#273](https://github.com/openmethane/openmethane-prior/pull/273))


## openmethane-prior v1.8.1 (2026-12-16)

### 🐛 Bug Fixes

- Fetched NOPTA offshore wells and titles from NOPTA's new GIS service, after the old service stopped responding. ([#272](https://github.com/openmethane/openmethane-prior/pull/272))


## openmethane-prior v1.8.0 (2026-11-26)

### 🎉 Improvements

- Switched wetland emissions to SatWetCH4 v2.0, published on Zenodo. Monthly data now extends to the end of 2024, and wetland emissions across Australia are about 0.25% lower. ([#259](https://github.com/openmethane/openmethane-prior/pull/259))
- Conservative regridding now crops the source data to the domain before regridding. The wetlands and fire sectors read only that region from their inputs, which cuts the wetlands sector's peak memory from about 11 GB to 250 MB, and termite and livestock build smaller regridding weights. Cached regridding weights are now named after the source grid they were built for, so existing weights files are ignored and rebuilt once. Domains crossing the antimeridian, or lying west of Greenwich with a source whose longitudes run from 0° to 360° such as GFAS, now regrid correctly instead of missing source data. ([#264](https://github.com/openmethane/openmethane-prior/pull/264))
- Reduced the memory use and run time of remapping the land-use and night-lights rasters onto the domain and inventory grids, which mostly affects the agriculture and lulucf sectors. ([#265](https://github.com/openmethane/openmethane-prior/pull/265))

### 🐛 Bug Fixes

- Fixed the oil and gas sector failing with `AttributeError: 'numpy.ndarray' object has no attribute 'values'` when the domain differs from the inventory domain. ([#230](https://github.com/openmethane/openmethane-prior/pull/230))
- Fixed gas supply emissions on domains covering only part of a state, which received the whole state's gas supply instead of the share falling inside the domain. ([#250](https://github.com/openmethane/openmethane-prior/pull/250))
- Fixed raster cells near the curved edges of a domain being left out when remapping rasters, and inputs with `(x, y)`-ordered dimensions giving wrong sums. Outputs for current domains are unchanged. ([#265](https://github.com/openmethane/openmethane-prior/pull/265))

### 📚 Improved Documentation

- Described how agents preparing a change review it from a fresh context before opening a pull request, in the development guide. ([#261](https://github.com/openmethane/openmethane-prior/pull/261))

### 🔧 Trivial/Internal Changes

- [#233](https://github.com/openmethane/openmethane-prior/pull/233), [#262](https://github.com/openmethane/openmethane-prior/pull/262), [#266](https://github.com/openmethane/openmethane-prior/pull/266), [#267](https://github.com/openmethane/openmethane-prior/pull/267)


## openmethane-prior v1.7.4 (2026-11-12)

### 🎉 Improvements

- The coal sector now logs a warning for each Safeguard Mechanism facility that can't be matched to a coal mine. That facility's emissions stay in the sector total and are distributed with the remaining inventory, as in the oil and gas and waste sectors. ([#235](https://github.com/openmethane/openmethane-prior/pull/235))

### 🐛 Bug Fixes

- Fix nearest-neighbour regridding between aligned grids with a different number of cells in x and y ([#232](https://github.com/openmethane/openmethane-prior/pull/232))
- Fixed the coal sector scaling Safeguard Mechanism emissions to the run period using a 365-day year, which overstated them by 1/366 in FY 2023-24. Coal now uses the same period scaling as the oil and gas and waste sectors. ([#235](https://github.com/openmethane/openmethane-prior/pull/235))
- Fixed reading the Safeguard facility locations Google Sheet when it has extra or mostly empty columns, which could return almost no locations or fail the oil and gas sector. ([#238](https://github.com/openmethane/openmethane-prior/pull/238))
- Upgraded dependencies with known security vulnerabilities, including pillow, tornado, urllib3, requests and python-dotenv. ([#241](https://github.com/openmethane/openmethane-prior/pull/241))
- Oil and gas emission sources with only some weights missing now raise an error, instead of producing a sector estimate which is entirely NaN. ([#246](https://github.com/openmethane/openmethane-prior/pull/246))

### 📚 Improved Documentation

- Added guidance on deciding whether a pull request needs review, and a review line at the top of the pull request template. ([#247](https://github.com/openmethane/openmethane-prior/pull/247))

### 🔧 Trivial/Internal Changes

- [#245](https://github.com/openmethane/openmethane-prior/pull/245), [#248](https://github.com/openmethane/openmethane-prior/pull/248), [#251](https://github.com/openmethane/openmethane-prior/pull/251)


## openmethane-prior v1.7.3 (2026-10-28)

### 🎉 Improvements

- Updated livestock sector to distribute inventory emissions for cattle and sheep using CSIRO gridded livestock emissions, and moved swine and other livestock into the agriculture sector. ([#223](https://github.com/openmethane/openmethane-prior/pull/223))

### 🐛 Bug Fixes

- Safeguard Mechanism emissions for oil and gas facilities are now allocated only over the days the facility was operating, for facilities which started or stopped operating partway through a reporting year. ([#226](https://github.com/openmethane/openmethane-prior/pull/226))
- Updated certifi to 2026.10.23 so the container no longer trusts the root CAs affected by the October 2026 eMudhra intermediate key compromise. ([#234](https://github.com/openmethane/openmethane-prior/pull/234))


## openmethane-prior v1.7.2 (2026-09-20)

### 🆕 Features

- Adds handle_existing config, with values "overwrite" (default) and "skip".
  If set to "skip", no processing will be performed when output already exists
  at the configured output path. Can be controlled via the `EXISTING_OUTPUT`
  environment variable. ([#219](https://github.com/openmethane/openmethane-prior/pull/219))


## openmethane-prior v1.7.1 (2026-09-03)

### ⚠️ Breaking Changes

- The `land_mask` variable in the prior emissions output is now stored as an 8-bit integer instead of a 64-bit integer, since it only ever holds the values 0 and 1. The values it reports are unchanged. ([#213](https://github.com/openmethane/openmethane-prior/pull/213))
- Removed the deprecated `OCH4_TOTAL` and `LANDMASK` variables from the prior emissions output. These were deprecated in favour of `ch4_total` and `land_mask` respectively, which carry the same values. ([#215](https://github.com/openmethane/openmethane-prior/pull/215))

### 🎉 Improvements

- Reduced the size of the prior emissions output substantially by compressing emissions layers across the whole time period rather than within each time step, and by compressing the grid metadata variables copied from the domain. A month of output for the Australian 10km domain shrank from 116MB to 63MB, with no change to the values. ([#213](https://github.com/openmethane/openmethane-prior/pull/213))

### 🐛 Bug Fixes

- Restore the `state` annotation on gas pipeline emission sources, which was
  removed when the Geoscience Australia pipelines dataset changed format. The
  state is now derived by intersecting pipeline shapes with state shapes.

  The new dataset no longer splits a pipeline into a separate entity per state,
  so pipelines which cross a state border are split at the border, with their
  length divided between the segments in proportion to the length in each state.
  Offshore pipelines are attributed to the nearest state. ([#218](https://github.com/openmethane/openmethane-prior/pull/218))


## openmethane-prior v1.7.0 (2026-08-18)

### ⚠️ Breaking Changes

- Update Docker image from bookworm-based images to trixie ([#192](https://github.com/openmethane/openmethane-prior/pull/192))
- Update default python version from 3.11 to 3.12 ([#192](https://github.com/openmethane/openmethane-prior/pull/192))
- Changes to the docker image:
  - Run as non-root `app` user (uid: 1000) in docker container
  - App is moved from `/opt/project` to `/app`

  ([#211](https://github.com/openmethane/openmethane-prior/pull/211))


## openmethane-prior v1.6.2 (2026-08-14)

### 🐛 Bug Fixes

- Restore NT oil well filtering based on the PURPOSE field ([#209](https://github.com/openmethane/openmethane-prior/pull/209))
- Fix Safeguard CSV failing to parse due to windows-1252 encoding ([#210](https://github.com/openmethane/openmethane-prior/pull/210))

### 📚 Improved Documentation

- Added documentation for visualising prior outputs, including recommended flux unit conversions and a basic QGIS workflow. ([#208](https://github.com/openmethane/openmethane-prior/pull/208))


## openmethane-prior v1.6.1 (2026-07-15)

### 🎉 Improvements

- Extracted shared `filter_by_anzsic_code_family()` helper to remove duplicated ANZSIC code family filtering in NPI, Safeguard, and oil/gas site sources. Fixed `simplify_anzsic_code()` so subdivision codes ending in zero (e.g. "30") are not over-shortened. ([#200](https://github.com/openmethane/openmethane-prior/pull/200))
- Only runs tests and actions which need credentials for internal PRs and pushes ([#202](https://github.com/openmethane/openmethane-prior/pull/202))

### 🐛 Bug Fixes

- Fix failing tests due to updated ANGA inventory ([#204](https://github.com/openmethane/openmethane-prior/pull/204))
- Remove NT oil well filtering based on the PURPOSE field which no longer contains accurate data ([#207](https://github.com/openmethane/openmethane-prior/pull/207))


## openmethane-prior v1.6.0 (2026-06-17)

### 🆕 Features

- Update wetlands sector implementations to use SatWet-GIEMS dataset ([#184](https://github.com/openmethane/openmethane-prior/pull/184))


## openmethane-prior v1.5.0 (2026-06-14)

### ⚠️ Breaking Changes

- Remove IVENTORY_DOMAIN_PATH env variable and config ([#188](https://github.com/openmethane/openmethane-prior/pull/188))

### 🆕 Features

- Utilise state-based petroleum well and borehole datasets to locate oil and gas emission sources ([#161](https://github.com/openmethane/openmethane-prior/pull/161))
- Add possible oil and gas infrastructure and facility emission sources ([#167](https://github.com/openmethane/openmethane-prior/pull/167))
- Add Safeguard Mechanism facilities to oil & gas sector ([#170](https://github.com/openmethane/openmethane-prior/pull/170))
- Add gas supply and pipeline locations to oil and gas sector ([#191](https://github.com/openmethane/openmethane-prior/pull/191))
- Allow storing static data in a separate path ([#193](https://github.com/openmethane/openmethane-prior/pull/193))
- Add Safeguard Mechanism facilities to waste sector ([#197](https://github.com/openmethane/openmethane-prior/pull/197))

### 🎉 Improvements

- Refactor and centralise conservative regridding in fire, termite and wetlands sectors ([#186](https://github.com/openmethane/openmethane-prior/pull/186))
- Simplify domain handling in PriorConfig ([#188](https://github.com/openmethane/openmethane-prior/pull/188))
- Fetch UNFCCC codes and level names from unofficial ANGA website API ([#194](https://github.com/openmethane/openmethane-prior/pull/194))

### 🐛 Bug Fixes

- Update Safeguard baselines CSV parsing to reflect updated format ([#189](https://github.com/openmethane/openmethane-prior/pull/189))
- Fix prior failing when DOMAIN_PATH is a file path ([#195](https://github.com/openmethane/openmethane-prior/pull/195))
- Ensure output doesn't include NaN values or MaskedArrays ([#198](https://github.com/openmethane/openmethane-prior/pull/198))


## openmethane-prior v1.4.1 (2026-04-27)

### 🐛 Bug Fixes

- Fix GitHub Actions build version check to include TAG_VERSION env var ([#177](https://github.com/openmethane/openmethane-prior/pull/177))


## openmethane-prior v1.4.0 (2026-04-27)

### 🎉 Improvements

- Fetch ANGA inventory data directly via the JSON API ([#171](https://github.com/openmethane/openmethane-prior/pull/171))

### 🐛 Bug Fixes

- Fix "patch" version bump adding an extra increment during release ([#160](https://github.com/openmethane/openmethane-prior/pull/160))
- Allocate ANGA inventory emissions based on Australian financial year ([#171](https://github.com/openmethane/openmethane-prior/pull/171))

### 🔧 Trivial/Internal Changes

- [#162](https://github.com/openmethane/openmethane-prior/pull/162), [#163](https://github.com/openmethane/openmethane-prior/pull/163)


## openmethane-prior v1.3.0 (2026-01-27)

### ⚠️ Breaking Changes

- Replace data sources specified in .env with DataSources managed by DataManager

  If input files in .env have been changed from the default values (.env.example),
  these overrides will no longer be read. The URL in the corresponding DataSource
  must be updated to reflect the override, or a new DataSource must be created
  to reflect the custom resource. ([#125](https://github.com/openmethane/openmethane-prior/pull/125))
- Individual layers can no longer be run as standalone scripts

  See the updated README for details on using the omPrior.py --sectors argument
  to run a subset of sectors. ([#135](https://github.com/openmethane/openmethane-prior/pull/135))
- Replace `poetry` with `uv` for dependency and package management. Developers
  will need to [install uv](https://docs.astral.sh/uv/getting-started/installation/)
  and run `uv sync` in the repo after updating.

  If you are just using Docker containers, no change is necessary. ([#155](https://github.com/openmethane/openmethane-prior/pull/155))

### 🆕 Features

- Add Safeguard Mechanism emissions data source ([#139](https://github.com/openmethane/openmethane-prior/pull/139))
- Add Safeguard Mechanism emissions to coal sector ([#144](https://github.com/openmethane/openmethane-prior/pull/144))
- Add INPUT_CACHE for persisting remote data sources locally ([#151](https://github.com/openmethane/openmethane-prior/pull/151))

### 🎉 Improvements

- - Replace `mask_array_by_sequence` with `numpy.isin` ([#124](https://github.com/openmethane/openmethane-prior/pull/124))
- Reorganise internal source code structure into lib, sectors and data_sources folders ([#134](https://github.com/openmethane/openmethane-prior/pull/134))
- Reorganise all sector implementations into separate modules ([#135](https://github.com/openmethane/openmethane-prior/pull/135))
- Update land use data source with the updated 2020-2021 NLUM dataset ([#136](https://github.com/openmethane/openmethane-prior/pull/136))
- Split "fugitive" sector into "coal" and "oil and gas" sectors ([#141](https://github.com/openmethane/openmethane-prior/pull/141))
- Add AustraliaPriorSector which allows specifying ANZSIC codes covered by the sector ([#142](https://github.com/openmethane/openmethane-prior/pull/142))
- Replace successive assertions with a single large assertion in test_009_prior_emissions_ds ([#146](https://github.com/openmethane/openmethane-prior/pull/146))
- Update Climate TRACE dataset used by coal sector ([#147](https://github.com/openmethane/openmethane-prior/pull/147))
- Replace Land Use data with Climate TRACE emissions sources in waste sector ([#148](https://github.com/openmethane/openmethane-prior/pull/148))
- Improve performance and correctness of `regrid_any` and `remap_raster` ([#153](https://github.com/openmethane/openmethane-prior/pull/153))
- Remove reliance on environment variables for configuration in tests ([#156](https://github.com/openmethane/openmethane-prior/pull/156))

### 🐛 Bug Fixes

- Fix prior failing on dates outside the available inventory data ([#131](https://github.com/openmethane/openmethane-prior/pull/131))
- Remove pixel center offsetting in remap_raster which is already handled by rioxarray ([#154](https://github.com/openmethane/openmethane-prior/pull/154))
- Fix empty folders being created in `tests/` when tests are run ([#158](https://github.com/openmethane/openmethane-prior/pull/158))


## openmethane-prior v1.2.0 (2025-09-18)

### 🆕 Features

- Add UNFCCC category classification to prior sector layers ([#121](https://github.com/openmethane/openmethane-prior/pull/121))
- Source inventory data from [National Greenhouse Accounts](https://greenhouseaccounts.climatechange.gov.au/) "Paris Agreement" dataset ([#122](https://github.com/openmethane/openmethane-prior/pull/122))


## openmethane-prior v1.1.0 (2025-08-31)

### ⚠️ Breaking Changes

- Replace INVENTORY_DOMAIN_NAME and INVENTORY_DOMAIN_VERSION env variables with INVENTORY_DOMAIN_FILE for specifying the inventory domain ([#118](https://github.com/openmethane/openmethane-prior/pull/118))
- Replace DOMAIN_NAME and DOMAIN_VERSION env variables with DOMAIN_FILE for specifying the input domain ([#118](https://github.com/openmethane/openmethane-prior/pull/118))

### 🎉 Improvements

- Update tests to use au-test domain instead of full aust10km domain ([#116](https://github.com/openmethane/openmethane-prior/pull/116))


## openmethane-prior v1.0.0 (2025-08-22)

### ⚠️ Breaking Changes

- Output changes:
  - `OCH4_{SECTOR}` output variables have been renamed to `ch4_sector_{name}`
  - `OCH4_{SECTOR}` variables which previously produced a single time-step are
    now expanded to include a time step for each day in the period
  - Output file coordinates have been normalised to ('time', 'vertical', 'y', 'x')
    to follow CF Conventions

  ([#70](https://github.com/openmethane/openmethane-prior/pull/70))
- Default output filename has been changed from `out-om-domain-info.nc` to
  `prior_emissions.nc` ([#75](https://github.com/openmethane/openmethane-prior/pull/75))
- Official Open Methane domains will now follow a simple incremental versioning
  scheme (v1, v2, etc.) rather than semver (v1.0.0) ([#78](https://github.com/openmethane/openmethane-prior/pull/78))
- Major updates to the domain info file will require re-creating existing domain definitions ([#106](https://github.com/openmethane/openmethane-prior/pull/106))

### 🗑️ Deprecations

- Output deprecations:
  - `OCH4_TOTAL` output variable is deprecated in favour of `ch4_total`
  - `LANDMASK` output variable is deprecated in favour of `land_mask`
  - These deprecated outputs will be removed in the next release

  ([#70](https://github.com/openmethane/openmethane-prior/pull/70))

### 🎉 Improvements

- Test coverage has been improved and several low-value, high-cost tests have
  been disabled until they can be improved ([#70](https://github.com/openmethane/openmethane-prior/pull/70))
- Output now follows more CF Conventions including projection details, bounds,
  and standard attributes for all data layers ([#70](https://github.com/openmethane/openmethane-prior/pull/70))
- Improvements to test maintainability and consistency ([#74](https://github.com/openmethane/openmethane-prior/pull/74))
- Add internal Grid utility class to provide common grid and coordinate logic ([#81](https://github.com/openmethane/openmethane-prior/pull/81))
- Add grid "slug" or short name to output file ([#82](https://github.com/openmethane/openmethane-prior/pull/82))
- Add "cell_name" to output file with a short unique name for each grid cell ([#83](https://github.com/openmethane/openmethane-prior/pull/83))
- Start date and end date can now be specified via START_DATE and END_DATE environment variables ([#84](https://github.com/openmethane/openmethane-prior/pull/84))
- Output will only be written to disk at the end of processing ([#85](https://github.com/openmethane/openmethane-prior/pull/85))
- Fix Grid performance by removing `@property` usage ([#86](https://github.com/openmethane/openmethane-prior/pull/86))
- Add `Grid.lonlat_to_cell_index` method which works efficiently on lists ([#86](https://github.com/openmethane/openmethane-prior/pull/86))
- Adopt standard reprojection approach using Grid class throughout the project ([#87](https://github.com/openmethane/openmethane-prior/pull/87))
- Apply land mask to emissions sources that should only occur on land ([#88](https://github.com/openmethane/openmethane-prior/pull/88))
- Replace print statements with configurable logger ([#100](https://github.com/openmethane/openmethane-prior/pull/100))
- add inventory mask ([#103](https://github.com/openmethane/openmethane-prior/pull/103))
- use inventory mask on relevant sectors ([#105](https://github.com/openmethane/openmethane-prior/pull/105))
- Remove XORIG and YORIG from domain format, use x_bounds and y_bounds instead ([#112](https://github.com/openmethane/openmethane-prior/pull/112))
- Add create_subset_domain script to make it easier to create a domain inside aust10km ([#113](https://github.com/openmethane/openmethane-prior/pull/113))
- Allow prior domains that dont share projection with the inventory ([#115](https://github.com/openmethane/openmethane-prior/pull/115))

### 🐛 Bug Fixes

- Fix reprojection in agriculture, LULUCF and waste layers ([#90](https://github.com/openmethane/openmethane-prior/pull/90))
- Add `grid_mapping` attribute to `land_mask` output variable ([#92](https://github.com/openmethane/openmethane-prior/pull/92))
- Disable _FillValue in output meta variables like coords and bounds ([#92](https://github.com/openmethane/openmethane-prior/pull/92))
- Remove intermediates generated with reproject_tiff which are no longer used ([#99](https://github.com/openmethane/openmethane-prior/pull/99))
- Added the grid projection offsets in XORIG/YORIG to the Grid projection ([#106](https://github.com/openmethane/openmethane-prior/pull/106))
- fixing national inventory normalisation ([#114](https://github.com/openmethane/openmethane-prior/pull/114))


## openmethane-prior v0.3.0 (2025-01-12)

### 🎉 Improvements

- Make OPENMETHANE_PRIOR_VERSION environment variable available inside the container ([#60](https://github.com/openmethane/openmethane-prior/pull/60))

### 🐛 Bug Fixes

- Fix actions incorrectly populating container image version ([#61](https://github.com/openmethane/openmethane-prior/pull/61))

### 🔧 Trivial/Internal Changes

- [#53](https://github.com/openmethane/openmethane-prior/pull/53)


## openmethane-prior v0.2.0 (2024-11-21)

### 🎉 Improvements

- Adopt common release process from openmethane/openmethane

  Adopt common docker build workflow from openmethane/openmethane ([#57](https://github.com/openmethane/openmethane-prior/pull/57))
