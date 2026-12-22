import pandas as pd
import xarray as xr
from data import isnobal


def dataset():
    return xr.Dataset(
        {
            "specific_mass": (
                ("time", "y", "x"),
                [
                    [[25.4, 50.8], [76.2, 101.6]],
                    [[254.0, 508.0], [762.0, 1016.0]],
                    [[12.7, 38.1], [63.5, 88.9]],
                ],
                {"grid_mapping": "projection"},
            ),
            "thickness": (
                ("time", "y", "x"),
                [
                    [[0.0254, 0.0508], [0.0762, 0.1016]],
                    [[0.254, 0.508], [0.762, 1.016]],
                    [[0.0127, 0.0381], [0.0635, 0.0889]],
                ],
            ),
            "projection": (
                (),
                0,
                {
                    "grid_mapping_name": "latitude_longitude",
                    "semi_major_axis": 6378137.0,
                    "inverse_flattening": 298.257223563,
                },
            ),
        },
        coords={
            "time": pd.to_datetime(
                ["2026-10-01", "2026-10-02", "2026-10-04"]
            ),
            "x": [-106.0, -105.9],
            "y": [38.0, 38.1],
        },
    )


def test_water_years_include_single_year():
    assert list(isnobal.water_years("2026-10-01", "2027-09-30")) == [2027]


def test_water_years_include_october_range():
    assert list(isnobal.water_years("2026-09-30", "2026-10-01")) == [
        2026,
        2027,
    ]


def test_water_years_include_multiple_years():
    assert list(isnobal.water_years("2025-10-01", "2026-10-01")) == [
        2026,
        2027,
    ]


def test_series_conversion_uses_inches():
    result = isnobal._series_from_dataset(
        dataset(), 38.0, -106.0, "2026-10-01", "2026-10-01"
    )

    assert result["swe"]["value"].to_list() == [1.0]
    assert result["depth"]["value"].to_list() == [1.0]


def test_series_uses_nearest_grid_cell():
    result = isnobal._series_from_dataset(
        dataset(), 38.09, -105.91, "2026-10-01", "2026-10-01"
    )

    assert result["swe"]["value"].to_list() == [4.0]
    assert result["depth"]["value"].to_list() == [4.0]


def test_series_filters_requested_dates():
    result = isnobal._series_from_dataset(
        dataset(), 38.0, -106.0, "2026-10-02", "2026-10-03"
    )

    assert result["swe"]["date"].to_list() == [
        pd.Timestamp("2026-10-02")
    ]
    assert result["swe"]["value"].to_list() == [10.0]
    assert result["depth"]["value"].to_list() == [10.0]


def test_series_preserves_missing_days_as_gaps():
    result = isnobal._series_from_dataset(
        dataset(), 38.0, -106.0, "2026-10-01", "2026-10-04"
    )

    assert result["swe"]["date"].to_list() == [
        pd.Timestamp("2026-10-01"),
        pd.Timestamp("2026-10-02"),
        pd.Timestamp("2026-10-04"),
    ]


def test_geographic_coordinate_matches_station():
    x, y = isnobal._grid_coordinate(dataset(), 38.09, -105.91)

    assert x == -105.91
    assert y == 38.09
