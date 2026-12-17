import datetime
import os
import pathlib

import pytest

from openmethane_prior.lib.config import PriorConfig, fetch_domain


# This fixture will allow each test to setup the required env variables and
# then reset back to the initial env before the next test
@pytest.fixture()
def reset_env(monkeypatch):
    initial_env = dict(os.environ)
    os.environ.clear()

    yield

    # Reset environment to initial state
    os.environ.clear()
    os.environ.update(initial_env)


def test_prior_config_defaults(start_date, end_date):
    test_config = PriorConfig(
        domain_path="domain.nc",
        start_date=start_date,
        end_date=end_date,
    )

    assert test_config.domain_path == "domain.nc"
    assert test_config.start_date == start_date
    assert test_config.end_date == end_date

    # defaults
    assert test_config.sectors is None
    assert test_config.input_path == pathlib.Path("data/inputs")
    assert test_config.output_path == pathlib.Path("data/outputs")
    assert test_config.intermediates_path == pathlib.Path("data/intermediates")
    assert test_config.output_filename == "prior-emissions.nc"
    assert test_config.static_path == test_config.input_path
    assert test_config.input_cache is None
    assert test_config.handle_existing == "overwrite"

    test_config_none = PriorConfig(
        domain_path="domain.nc",
        start_date=start_date,
        end_date=end_date,
        input_path=None,
        output_path=None,
        intermediates_path=None,
        output_filename=None,
        handle_existing=None,
    )

    # defaults
    assert test_config_none.input_path == pathlib.Path("data/inputs")
    assert test_config_none.output_path == pathlib.Path("data/outputs")
    assert test_config_none.intermediates_path == pathlib.Path("data/intermediates")
    assert test_config_none.static_path == test_config_none.input_path
    assert test_config_none.output_filename == "prior-emissions.nc"
    assert test_config_none.handle_existing == "overwrite"


def test_prior_config_handle_existing_skip(start_date, end_date):
    test_config = PriorConfig(
        domain_path="domain.nc",
        start_date=start_date,
        end_date=end_date,
        handle_existing="skip",
    )

    assert test_config.handle_existing == "skip"


def test_prior_config_full(tmp_path: pathlib.Path, start_date, end_date):
    test_config = PriorConfig(
        domain_path="domain.nc",
        start_date=start_date,
        end_date=end_date,
        input_path=tmp_path / "in",
        output_path=tmp_path / "out",
        intermediates_path=tmp_path / "inter",
        static_path=tmp_path / "static",
        output_filename="out.nc",
    )

    assert test_config.output_file == tmp_path / "out" / "out.nc"
    assert test_config.static_path == tmp_path / "static"
    assert test_config.static_path != test_config.input_path


def test_prior_config_prepare_paths_creates_static(tmp_path: pathlib.Path, start_date, end_date):
    static_path = tmp_path / "static"
    test_config = PriorConfig(
        domain_path="domain.nc",
        start_date=start_date,
        end_date=end_date,
        input_path=tmp_path / "in",
        output_path=tmp_path / "out",
        intermediates_path=tmp_path / "inter",
        static_path=static_path,
    )

    assert not test_config.input_path.exists()
    assert not test_config.intermediates_path.exists()
    assert not test_config.output_path.exists()
    assert not test_config.static_path.exists()

    test_config.prepare_paths()

    assert test_config.input_path.exists()
    assert test_config.intermediates_path.exists()
    assert test_config.output_path.exists()
    assert test_config.static_path.exists()


def test_prior_config_to_yaml(start_date, end_date):
    test_config = PriorConfig(
        domain_path="domain.nc",
        start_date=start_date,
        end_date=end_date,
        input_path=pathlib.Path("data/input"),
        output_path=pathlib.Path("data/out"),
        intermediates_path=pathlib.Path("data/inter"),
        static_path=pathlib.Path("data/in"),
    )

    assert (
        test_config.to_yaml()
        == """domain_path: domain.nc
end_date: 2022-12-08 00:00:00
handle_existing: overwrite
input_cache: null
input_path: data/input
intermediates_path: data/inter
link_cached_inputs: false
output_filename: prior-emissions.nc
output_path: data/out
sectors: null
start_date: 2022-12-07 00:00:00
static_path: data/in
"""
    )


def test_prior_config_from_env(reset_env, start_date, end_date):
    os.environ["DOMAIN_FILE"] = "env-domain.nc"
    os.environ["START_DATE"] = "2023-01-01"
    os.environ["END_DATE"] = "2023-01-31"
    os.environ["SECTORS"] = "agriculture,coal,waste"
    os.environ["INPUTS"] = "env/in"
    os.environ["OUTPUTS"] = "env/out"
    os.environ["INTERMEDIATES"] = "env/inter"
    os.environ["STATIC_INPUTS"] = "env/static"
    os.environ["INPUT_CACHE"] = "env/cache"
    os.environ["OUTPUT_FILENAME"] = "env-output.nc"
    os.environ["EXISTING_OUTPUT"] = "skip"

    test_config = PriorConfig.from_env()

    assert test_config.domain_path == "env-domain.nc"
    assert test_config.start_date == datetime.datetime(2023, 1, 1, 0, 0, 0)
    assert test_config.end_date == datetime.datetime(2023, 1, 31, 0, 0, 0)
    assert test_config.sectors == ("agriculture", "coal", "waste")
    assert test_config.input_path == pathlib.Path("env/in")
    assert test_config.output_path == pathlib.Path("env/out")
    assert test_config.intermediates_path == pathlib.Path("env/inter")
    assert test_config.static_path == pathlib.Path("env/static")
    assert test_config.input_cache == pathlib.Path("env/cache")
    assert test_config.output_filename == "env-output.nc"
    assert test_config.handle_existing == "skip"


def test_prior_config_input_cache(tmp_path: pathlib.Path, start_date, end_date):
    generic_params = dict(domain_path="domain.nc", start_date=start_date)

    data_path = tmp_path / "data"
    cache_path = tmp_path / "cache-test"

    # created some cached content
    (cache_path / "inputs").mkdir(parents=True)
    cache_test_contents = f"cache test {datetime.datetime.now()}"
    with open(cache_path / "inputs/cache-test.txt", "w") as cache_test_file:
        cache_test_file.write(cache_test_contents)

    # create a config with input_cache
    test_config = PriorConfig(
        **generic_params,
        input_path=data_path / "input-test",
        input_cache=cache_path,
    )

    assert not (test_config.input_path / "cache-test.txt").exists()

    test_config.load_cached_inputs()

    assert (test_config.input_path / "cache-test.txt").exists()

    with open(test_config.input_path / "cache-test.txt") as input_file:
        assert input_file.read() == cache_test_contents

    # create a new input in the prior input folder
    cache_test_updated = f"cache updated {datetime.datetime.now()}"
    with open(test_config.input_path / "cache-update.txt", "w") as cache_test_file:
        cache_test_file.write(cache_test_updated)

    # the new file is not copied to the cache yet
    assert not (cache_path / "inputs/cache-update.txt").exists()

    # reassign the variable to trigger the PriorConfig deconstructor
    test_config.cache_inputs()

    # updated inputs are copied back to the cache
    assert (cache_path / "inputs/cache-update.txt").exists()
    with open(cache_path / "inputs/cache-update.txt") as input_file:
        assert input_file.read() == cache_test_updated

    # create a config with a different input_cache
    test_config = PriorConfig(
        **generic_params,
        input_path=data_path / "new-input",
        input_cache=data_path / "new-cache",
    )

    # the file from the cache is NOT copied
    assert not (test_config.input_path / "cache-test.txt").exists()


@pytest.fixture()
def fake_input_cache(tmp_path) -> pathlib.Path:
    """A small input cache with a top-level file and a file in a subfolder."""
    cache_path = tmp_path / "cache"
    (cache_path / "inputs/subfolder").mkdir(parents=True)
    (cache_path / "inputs/cached.txt").write_text("cached")
    (cache_path / "inputs/subfolder/nested.txt").write_text("nested")
    return cache_path


def test_prior_config_load_cached_inputs_link(tmp_path, fake_input_cache, start_date):
    test_config = PriorConfig(
        domain_path="domain.nc",
        start_date=start_date,
        input_path=tmp_path / "data/inputs",
        input_cache=fake_input_cache,
        link_cached_inputs=True,
    )

    test_config.load_cached_inputs()

    linked = test_config.input_path / "cached.txt"
    assert linked.is_symlink()
    assert linked.resolve() == (fake_input_cache / "inputs/cached.txt").resolve()
    assert linked.read_text() == "cached"

    nested = test_config.input_path / "subfolder/nested.txt"
    assert not nested.parent.is_symlink()
    assert nested.is_symlink()
    assert nested.read_text() == "nested"


def test_prior_config_load_cached_inputs_link_keeps_existing(
    tmp_path, fake_input_cache, start_date
):
    test_config = PriorConfig(
        domain_path="domain.nc",
        start_date=start_date,
        input_path=tmp_path / "data/inputs",
        input_cache=fake_input_cache,
        link_cached_inputs=True,
    )
    test_config.input_path.mkdir(parents=True)
    (test_config.input_path / "cached.txt").write_text("local")

    test_config.load_cached_inputs()

    existing = test_config.input_path / "cached.txt"
    assert not existing.is_symlink()
    assert existing.read_text() == "local"
    assert (fake_input_cache / "inputs/cached.txt").read_text() == "cached"


def test_prior_config_load_cached_inputs_copy(tmp_path, fake_input_cache, start_date):
    test_config = PriorConfig(
        domain_path="domain.nc",
        start_date=start_date,
        input_path=tmp_path / "data/inputs",
        input_cache=fake_input_cache,
    )

    test_config.load_cached_inputs()

    copied = test_config.input_path / "subfolder/nested.txt"
    assert not copied.is_symlink()
    assert copied.read_text() == "nested"


def test_prior_config_cache_inputs_skips_links(tmp_path, fake_input_cache, start_date):
    test_config = PriorConfig(
        domain_path="domain.nc",
        start_date=start_date,
        input_path=tmp_path / "data/inputs",
        input_cache=fake_input_cache,
        link_cached_inputs=True,
    )
    test_config.load_cached_inputs()
    (test_config.input_path / "subfolder/fetched.txt").write_text("fetched")

    test_config.cache_inputs()

    # linked files are left as they are, not copied onto themselves
    assert not (fake_input_cache / "inputs/cached.txt").is_symlink()
    assert (fake_input_cache / "inputs/cached.txt").read_text() == "cached"
    assert (fake_input_cache / "inputs/subfolder/nested.txt").read_text() == "nested"
    # newly fetched files are cached
    assert (fake_input_cache / "inputs/subfolder/fetched.txt").read_text() == "fetched"


# ---------------------------------------------------------------------------
# fetch_domain tests
# ---------------------------------------------------------------------------


@pytest.fixture()
def input_path(tmp_path):
    path = tmp_path / "inputs"
    path.mkdir()
    return path


@pytest.fixture()
def mock_retrieve(mocker):
    return mocker.patch("urllib.request.urlretrieve")


def test_fetch_domain_returns_path_under_input_path(input_path, mock_retrieve):
    """Returned path is always input_path / basename(path_or_url)."""
    mock_retrieve.return_value = (str(input_path / "domain.nc"), None)
    result = fetch_domain("https://example.com/some/nested/domain.nc", input_path)
    assert result == input_path / "domain.nc"


def test_fetch_domain_downloads_url_when_file_missing(input_path, mock_retrieve):
    """Calls urlretrieve with the URL and destination path when file is absent."""
    url = "https://example.com/domain.nc"
    expected_dest = input_path / "domain.nc"
    mock_retrieve.return_value = (str(expected_dest), None)

    fetch_domain(url, input_path)

    mock_retrieve.assert_called_once_with(url=url, filename=expected_dest)


def test_fetch_domain_skips_download_when_file_exists(input_path, mock_retrieve):
    """Does not call urlretrieve when the destination file already exists."""
    (input_path / "domain.nc").touch()

    result = fetch_domain("https://example.com/domain.nc", input_path)

    mock_retrieve.assert_not_called()
    assert result == input_path / "domain.nc"


def test_fetch_domain_uses_basename_of_url(input_path, mock_retrieve):
    """Only the basename of a URL with path segments is used as the filename."""
    url = "https://example.com/v1/au-test/my-domain-file.nc"
    expected_dest = input_path / "my-domain-file.nc"
    mock_retrieve.return_value = (str(expected_dest), None)

    result = fetch_domain(url, input_path)

    assert result.name == "my-domain-file.nc"
    mock_retrieve.assert_called_once_with(url=url, filename=expected_dest)


def test_fetch_domain_reads_local_file_in_place(input_path, mock_retrieve):
    """Returns a local file's own path, without putting anything in input_path."""
    source = input_path.parent / "source" / "domain.nc"
    source.parent.mkdir()
    source.write_text("domain content")

    result = fetch_domain(str(source), input_path)

    mock_retrieve.assert_not_called()
    assert result == source
    assert list(input_path.iterdir()) == []


def test_fetch_domain_reads_local_file_over_a_cached_copy(input_path, mock_retrieve):
    """A file of the same name in input_path, such as one from an earlier run, isn't used."""
    source = input_path.parent / "source" / "domain.nc"
    source.parent.mkdir()
    source.write_text("source content")
    (input_path / "domain.nc").write_text("earlier content")

    result = fetch_domain(str(source), input_path)

    mock_retrieve.assert_not_called()
    assert result == source
    assert result.read_text() == "source content"


def test_fetch_domain_finds_a_file_name_in_input_path(input_path, mock_retrieve, monkeypatch):
    """A name that isn't a local file is looked for in input_path."""
    working_dir = input_path.parent / "elsewhere"
    working_dir.mkdir()
    monkeypatch.chdir(working_dir)
    (input_path / "domain.nc").write_text("domain content")

    result = fetch_domain("domain.nc", input_path)

    mock_retrieve.assert_not_called()
    assert result == input_path / "domain.nc"


def test_fetch_domain_refuses_a_missing_path(input_path, mock_retrieve):
    """A local path that doesn't exist isn't replaced by a file of the same name in input_path."""
    (input_path / "domain.nc").write_text("earlier content")
    missing = input_path.parent / "source" / "domain.nc"

    with pytest.raises(FileNotFoundError, match="doesn't exist"):
        fetch_domain(str(missing), input_path)

    mock_retrieve.assert_not_called()


def test_fetch_domain_refuses_a_file_name_not_in_input_path(input_path, mock_retrieve, monkeypatch):
    """A file name that is neither local nor in input_path isn't treated as a URL."""
    working_dir = input_path.parent / "elsewhere"
    working_dir.mkdir()
    monkeypatch.chdir(working_dir)

    with pytest.raises(FileNotFoundError, match="isn't in"):
        fetch_domain("domain.nc", input_path)

    mock_retrieve.assert_not_called()
