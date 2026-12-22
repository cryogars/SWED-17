from dataclasses import dataclass

import icechunk
import pandas as pd
import xarray as xr
from pyproj import CRS, Transformer

from data.nb_paths import ISNOBAL_DATA

# Hide the warning that local file storage is not safe for concurrent commits
icechunk.set_logs_filter("icechunk_arrow_object_store=error")

MM_PER_INCH = 25.4
M_PER_INCH = 0.0254


@dataclass(frozen=True)
class Variable:
    metric: str
    name: str
    conversion: float


VARIABLES = (
    Variable("swe", "specific_mass", MM_PER_INCH),
    Variable("depth", "thickness", M_PER_INCH),
)


def water_years(start_date: str, end_date: str) -> range:
    """
    Return the water years covered by a date range.

    Parameters
    ----------
    start_date, end_date : str
        Inclusive ISO-formatted date range.

    Returns
    -------
    range
        Water years needed to load the complete date range.
    """
    start = pd.Timestamp(start_date)
    end = pd.Timestamp(end_date)
    start_water_year = int(
        start.year if start.month >= 10 else start.year - 1
    )
    end_water_year = int(end.year if end.month >= 10 else end.year - 1)
    return range(start_water_year + 1, end_water_year + 2)


def _grid_coordinate(dataset: xr.Dataset, latitude: float, longitude: float):
    """
    Transform a station coordinate into the dataset grid CRS.

    Parameters
    ----------
    dataset : xarray.Dataset
        Dataset containing x/y coordinates and grid-mapping metadata.
    latitude, longitude : float
        Station coordinates in EPSG:4326.

    Returns
    -------
    tuple
        Station ``(x, y)`` coordinate in the dataset CRS.
    """
    projection_name = dataset["specific_mass"].attrs.get(
        "grid_mapping", "projection"
    )
    projection = dataset[projection_name].attrs
    grid_crs = CRS.from_cf(projection)

    if grid_crs.is_geographic:
        return longitude, latitude

    transformer = Transformer.from_crs(
        "EPSG:4326", grid_crs, always_xy=True
    )
    return transformer.transform(longitude, latitude)


def _series_from_dataset(
    dataset: xr.Dataset,
    latitude: float,
    longitude: float,
    start_date: str,
    end_date: str,
) -> dict:
    """
    Extract nearest-cell SWE and depth time series from one dataset.

    Parameters
    ----------
    dataset : xarray.Dataset
        iSnobal model dataset.
    latitude, longitude : float
        Station coordinates in EPSG:4326.
    start_date, end_date : str
        Inclusive ISO-formatted date range.

    Returns
    -------
    dict
        SWE and depth DataFrames with values converted to inches.
    """
    x, y = _grid_coordinate(dataset, latitude, longitude)
    station_data = dataset[[variable.name for variable in VARIABLES]].sel(
        time=slice(start_date, end_date)
    )
    station_data = station_data.sel(
        x=x, y=y, method="nearest"
    )
    station_data.load()
    dates = pd.to_datetime(station_data["time"].values)

    series = {}
    for variable in VARIABLES:
        data = pd.DataFrame(
            {
                "date": dates,
                "value": pd.to_numeric(
                    station_data[variable.name].values, errors="coerce"
                )
                / variable.conversion,
            }
        )
        series[variable.metric] = data.sort_values("date")
    return series


def station_series(
    domain: str,
    latitude: float,
    longitude: float,
    start_date: str,
    end_date: str,
) -> dict:
    """
    Load iSnobal SWE and depth at a station across water years.

    Parameters
    ----------
    domain : str
        iSnobal model domain containing the station.
    latitude, longitude : float
        Station coordinates in EPSG:4326.
    start_date, end_date : str
        Inclusive ISO-formatted date range.

    Returns
    -------
    dict
        SWE and depth DataFrames in inches, with dates in ascending order.
    """
    all_series = {variable.metric: [] for variable in VARIABLES}

    for water_year in water_years(start_date, end_date):
        path = (
            ISNOBAL_DATA / f"wy{water_year}" / domain.lower() / "pysnobal.zarr"
        )
        # Check that we have data for that year
        if not path.is_dir():
            continue

        repository = icechunk.Repository.open(
            icechunk.local_filesystem_storage(str(path))
        )
        with xr.open_zarr(
            repository.readonly_session(branch="main").store,
            consolidated=False,
            chunks=None,
        ) as dataset:
            current = _series_from_dataset(
                dataset, latitude, longitude, start_date, end_date
            )

        for metric, data in current.items():
            if not data.empty:
                all_series[metric].append(data)

    return {
        metric: (
            pd.concat(values, ignore_index=True)
            .drop_duplicates("date")
            .sort_values("date")
            if values
            else pd.DataFrame({"date": [], "value": []})
        )
        for metric, values in all_series.items()
    }
