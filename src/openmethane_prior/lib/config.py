import argparse
import datetime
import os
import pathlib
import shutil
import urllib.parse
import urllib.request
from functools import cache
from typing import Literal, Self

import attrs
import yaml
from attrs import field, frozen
from attrs.converters import default_if_none
from environs import Env

from .grid.domain import Domain


def _link_if_missing(src: str, dst: str):
    """`shutil.copytree` copy_function that symlinks `dst` to `src`, unless
    `dst` already exists.
    """
    if not os.path.lexists(dst):
        os.symlink(os.path.abspath(src), dst)


def _ignore_symlinks(directory: str, names: list[str]) -> list[str]:
    """`shutil.copytree` ignore function that skips symlinks."""
    return [name for name in names if os.path.islink(os.path.join(directory, name))]


@frozen
class PriorConfig:
    """Configuration used to describe the prior data sources and the output directories."""

    domain_path: pathlib.Path | str
    """URL or file path to the domain of interest. A file path is read where
    it is. A file name that isn't in the working directory is looked for in
    input_path"""

    start_date: datetime.datetime
    """Start of the period over which emissions should be estimated."""
    end_date: datetime.datetime | None = None
    """End of the period over which emissions should be estimated. If not
    provided, estimates will cover a single day specified by start_date."""

    sectors: tuple[str] | None = None
    """List of PriorSector names to process"""

    # workaround for from_env having to specify None values for missing paths
    # is to set the value using default_if_none
    input_path: pathlib.Path = field(
        default=None,
        converter=default_if_none(pathlib.Path("data/inputs")),
    )
    """Filesystem path where input files exist or should be fetched to."""
    output_path: pathlib.Path = field(
        default=None,
        converter=default_if_none(pathlib.Path("data/outputs")),
    )
    """Filesystem path where outputs should be created."""
    intermediates_path: pathlib.Path = field(
        default=None,
        converter=default_if_none(pathlib.Path("data/intermediates")),
    )
    """Filesystem path where intermediate artifacts should be stored."""

    output_filename: str = field(
        default=None,
        converter=default_if_none("prior-emissions.nc"),
    )
    """Filename to write the prior output to as a NetCDFv4 file in
    `output_path`"""

    handle_existing: Literal["overwrite", "skip"] = field(
        default=None,
        converter=default_if_none("overwrite"),
    )
    """How to handle existing output at the output location. Allowed values:
      - "overwrite" (default) - existing output will be overwritten
      - "skip" - exit early, leaving the existing output unmodified
    """

    static_path: pathlib.Path = None
    """Filesystem path where static input files exist or should be fetched to."""

    input_cache: pathlib.Path = None
    """If provided, a local path where remote inputs can be cached."""

    link_cached_inputs: bool = False
    """If True, load_cached_inputs symlinks files from input_cache instead of
    copying them. Meant for tests, where many runs share one large cache."""

    # __attrs_post_init__ is called automatically after the __init__ generated
    # by attrs has run.
    # @see: https://www.attrs.org/en/stable/init.html
    def __attrs_post_init__(self):
        # Note: __setattr__ is used due to frozen class attributes being read-only

        # if no static_path is provided, use the input_path
        if self.static_path is None:
            object.__setattr__(self, "static_path", self.input_path)
        # if no end_date is provided, estimate a single day specified by start_date
        if self.end_date is None:
            object.__setattr__(self, "end_date", self.start_date)

    def as_intermediate_file(self, name: str | pathlib.Path) -> pathlib.Path:
        """Return the full path to an intermediate file"""
        return self.intermediates_path / name

    def prepare_paths(self):
        """Create any configured directory paths that don't already exist."""
        self.input_path.mkdir(parents=True, exist_ok=True)
        self.intermediates_path.mkdir(parents=True, exist_ok=True)
        self.output_path.mkdir(parents=True, exist_ok=True)
        self.static_path.mkdir(parents=True, exist_ok=True)

    @property
    def _cache_paths(self):
        if self.input_cache is None:
            return None
        # TODO add control to disable caching dynamic data
        cache_paths = {
            self.input_path: self.input_cache / "inputs",
            self.intermediates_path: self.input_cache / "intermediates",
        }
        if self.static_path != self.input_path:
            cache_paths[self.static_path] = self.input_cache / "static"
        return cache_paths

    def load_cached_inputs(self):
        """Copy the contents of the cache into the corresponding data paths.

        If `link_cached_inputs` is set, files are symlinked instead of copied,
        and files already present in the data paths are left untouched.
        """
        if self.input_cache is None or self._cache_paths is None:
            return
        copy_function = _link_if_missing if self.link_cached_inputs else shutil.copy2
        for i, (data_path, cache_path) in enumerate(self._cache_paths.items()):
            if cache_path.exists():
                shutil.copytree(
                    src=cache_path,
                    dst=data_path,
                    copy_function=copy_function,
                    dirs_exist_ok=True,
                )

    def cache_inputs(self):
        """Cache inputs and intermediates for re-use on subsequent runs.

        Symlinks are skipped, since files linked by `load_cached_inputs`
        already live in the cache.
        """
        if self.input_cache is None or self._cache_paths is None:
            return
        for i, (data_path, cache_path) in enumerate(self._cache_paths.items()):
            if data_path.exists():
                shutil.copytree(
                    src=data_path,
                    dst=cache_path,
                    ignore=_ignore_symlinks,
                    dirs_exist_ok=True,
                )

    def to_yaml(self):
        attrs_dict = attrs.asdict(self)
        for i, (key, value) in enumerate(attrs_dict.items()):
            # cast Path objects to string for more terse output
            if isinstance(value, pathlib.Path):
                attrs_dict[key] = str(value)
        return yaml.dump(attrs_dict)

    @cache
    def domain(self) -> Domain:
        """Fetch and parse the domain file to return a readable Dataset and
        Grid definition.
        """
        domain_path = fetch_domain(self.domain_path, self.input_path)
        return Domain.from_file(domain_path)

    @property
    def crs(self):
        """Return the CRS used by the domain dataset"""
        return self.domain().crs

    @property
    def output_file(self):
        """Get the filename of the output domain"""
        return self.output_path / self.output_filename

    @classmethod
    def from_env(cls) -> Self:
        """Load config from environment variables, or an `.env` file."""
        env = Env(expand_vars=True)
        env.read_env(verbose=True)

        # read START_DATE and convert to a datetime at midnight
        start_date = env.date("START_DATE")
        start_date = datetime.datetime.combine(start_date, datetime.time.min)

        end_date = env.date("END_DATE", None)
        if end_date:
            end_date = datetime.datetime.combine(end_date, datetime.time.min)

        # split a string like "agriculture,coal,waste" into a list
        sectors = env.str("SECTORS", "").split(",")
        sectors = tuple([s for s in sectors if s != ""])  # filter out empty strings

        return cls(
            # required
            domain_path=env.str("DOMAIN_FILE"),
            start_date=start_date,
            end_date=end_date,
            # use defaults
            input_path=env.path("INPUTS", None),
            output_path=env.path("OUTPUTS", None),
            intermediates_path=env.path("INTERMEDIATES", None),
            static_path=env.path("STATIC_INPUTS", None),
            input_cache=env.path("INPUT_CACHE", None),
            output_filename=env.str("OUTPUT_FILENAME", None),
            handle_existing=env.str("EXISTING_OUTPUT", None),
            sectors=sectors if len(sectors) > 0 else None,
        )


def fetch_domain(
    path_or_url: pathlib.Path | str,
    input_path: pathlib.Path,
) -> pathlib.Path:
    """Return the path of the domain file to read.

    A local file is read where it is, so every part of a run reads the same
    domain. A URL is downloaded into `input_path` once, under its file name,
    and a bare file name that isn't a local file is looked for there.

    Raises
    ------
    FileNotFoundError
        If `path_or_url` is a local path that doesn't exist, or a file name
        that isn't in `input_path`.
    """
    as_path = pathlib.Path(path_or_url)
    if as_path.is_file():
        return as_path

    name = os.path.basename(str(path_or_url))
    is_url = bool(urllib.parse.urlparse(str(path_or_url)).scheme)
    # a missing path mustn't fall back to an older file of the same name
    if not is_url and str(path_or_url) != name:
        raise FileNotFoundError(f"Domain file {path_or_url} doesn't exist")

    domain_path = input_path / name
    if not os.path.exists(domain_path):
        if not is_url:
            raise FileNotFoundError(f"Domain file {name} isn't in {input_path}")
        save_path, response = urllib.request.urlretrieve(
            url=str(path_or_url),
            filename=domain_path,
        )
    return domain_path


def parse_cli_args():
    """
    Set up common CLI arguments that can be read in at start time.
    """
    parser = argparse.ArgumentParser(
        description="Calculate the prior methane emissions estimate for Open Methane"
    )
    parser.add_argument(
        "--start-date",
        type=lambda s: datetime.datetime.strptime(s, "%Y-%m-%d"),
        help="Start date in YYYY-MM-DD format",
    )
    parser.add_argument(
        "--end-date",
        type=lambda s: datetime.datetime.strptime(s, "%Y-%m-%d"),
        help="end date in YYYY-MM-DD format",
    )
    parser.add_argument(
        "--sectors",
        default=None,
        help="list of sectors to process, comma-separated",
    )

    return parser.parse_args()


def parse_cli_to_env():
    """
    Parse CLI arguments and set them as environment variables so they can be
    read in by the config.
    """
    args = parse_cli_args()

    if args.start_date is not None:
        os.environ["START_DATE"] = args.start_date.strftime("%Y-%m-%d")

    if args.end_date is not None:
        os.environ["END_DATE"] = args.end_date.strftime("%Y-%m-%d")

    if args.sectors is not None:
        os.environ["SECTORS"] = args.sectors
