import json
from datetime import date

import dash_bootstrap_components as dbc
import dash_leaflet as dl
import dash_mantine_components as dmc
from components.snotel_charts import (
    METRICS,
    empty_figure,
    station_figure,
    water_year_start,
)
from data.nb_paths import SWE_DB
from data.snotel import SnotelApiError

import dash
from dash import ALL, Input, Output, Patch, State, callback, ctx, dcc, html

dash.register_page(
    __name__, path="/snotel_stations", name="SNOTEL stations", order=3
)

QUERY = """
SELECT basin_name, ST_AsGeoJSON(geometry) AS geometry_json FROM isnobal_domains;
"""

STATION_QUERY = """
SELECT
    station_triplet,
    station_name,
    ST_Y(geometry) AS lat,
    ST_X(geometry) AS lon,
    elevation,
    basin_name
FROM stations_in_basin
ORDER BY station_name;
"""

MARKER_COLOR = "#235b8e"
MARKER_FILL = "#68a7d8"
SELECTED_COLOR = "#a23b2a"
SELECTED_FILL = "#e67b5e"
POLYGON_COLOR = "#d45b36"

STATION_MARKER_TYPE = "station-marker"
MARKER_RADIUS = 5
SELECTED_MARKER_RADIUS = 8
MARKER_FILL_OPACITY = 0.8
MARKER_WEIGHT = 1
SELECT_METRICS_MESSAGE = {
    "text": "Select SWE, snow depth, or both.",
    "x": 0.5,
    "y": 0.5,
    "xref": "paper",
    "yref": "paper",
    "showarrow": False,
    "font": {"size": 16},
}

def load_polygons() -> list:
    with SWE_DB.query(QUERY) as results:
        rows = results.fetchall()

    polygons = []
    for name, geometry_json in rows:
        ring = json.loads(geometry_json)["coordinates"][0][0]
        positions = [[lat, lon] for lon, lat in ring]

        polygons.append(
            dl.Polygon(
                positions=positions,
                color=POLYGON_COLOR,
                fillOpacity=0.18,
                children=dl.Popup(name),
            )
        )

    return polygons


def load_station_markers(stations) -> list:
    return [
        dl.CircleMarker(
            id={"type": STATION_MARKER_TYPE, "index": station_id},
            center=[lat, lon],
            radius=MARKER_RADIUS,
            pathOptions=marker_path_options(),
            n_clicks=0,
            children=[
                dl.Tooltip(f"{station_id}: {station_name} ({elevation} ft)")
            ],
        )
        for station_id, station_name, lat, lon, elevation, _basin_name in stations
    ]


def marker_path_options(selected=False) -> dict:
    return {
        "color": SELECTED_COLOR if selected else MARKER_COLOR,
        "fillColor": SELECTED_FILL if selected else MARKER_FILL,
        "fillOpacity": MARKER_FILL_OPACITY,
        "weight": MARKER_WEIGHT,
    }

def date_range_water_years() -> list:
    """
    Return a list of water years for the date range select
    """
    current_year = date.today().year
    water_years = []
    for year in range(2021, current_year + 1):
        start_date = date(year - 1, 10, 1).isoformat()
        end_date = date(year, 9, 30).isoformat()
        water_years.append(
            {"label": f"WY {year}", "value": [start_date, end_date]}
        )

    water_years.append(
        {
            "label": "Current WY",
            "value": [water_year_start().isoformat(), date.today().isoformat()],
        }
    )

    return water_years


def layout() -> dbc.Container:
    with SWE_DB.query(STATION_QUERY) as results:
        stations = results.fetchall()

    station_names = {
        station_id: station_name
        for (
            station_id,
            station_name,
            _lat,
            _lon,
            _elevation,
            _basin_name,
        ) in stations
    }
    station_locations = {
        station_id: [lat, lon, basin_name]
        for (
            station_id,
            _station_name,
            lat,
            lon,
            _elevation,
            basin_name,
        ) in stations
    }

    return dbc.Container(
        [
            dcc.Store(id="snotel-station-names", data=station_names),
            dcc.Store(id="snotel-station-locations", data=station_locations),
            dcc.Store(id="selected-snotel-stations", data=[]),
            dbc.Row(
                [
                    dbc.Col(
                        [
                            html.H3("SNOTEL Stations"),
                            dmc.MantineProvider(
                                dmc.MultiSelect(
                                    id="snotel-station-dropdown",
                                    data=[
                                        {
                                            "label": f"{station_names[station_id]} ({station_id})",
                                            "value": station_id,
                                        }
                                        for station_id in station_names
                                    ],
                                    value=[],
                                    placeholder="Choose stations, or click markers on the map",
                                    searchable=True,
                                    clearable=True,
                                    hidePickedOptions=False,
                                    maxDropdownHeight=300,
                                    nothingFoundMessage="No stations found",
                                    comboboxProps={"zIndex": 1200},
                                    mb="md",
                                ),
                            ),
                            dl.Map(
                                [
                                    dl.TileLayer(
                                        url="https://tile.openstreetmap.org/{z}/{x}/{y}.png",
                                        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
                                    ),
                                    *load_polygons(),
                                    *load_station_markers(stations),
                                ],
                                center=[38, -107],
                                zoom=6,
                                style={"width": "100%", "height": "70vh"},
                            ),
                        ],
                        width=5,
                    ),
                    dbc.Col(
                        [
                            html.H3("Station Data"),
                            dbc.Row(
                                [
                                    dbc.Col(
                                        html.Div(
                                            [
                                                dbc.Label(
                                                    "Date range",
                                                    className="mb-0 me-2",
                                                ),
                                                dmc.MantineProvider(
                                                    dmc.DatePickerInput(
                                                        id="snotel-date-range",
                                                        type="range",
                                                        value=[
                                                            water_year_start().isoformat(),
                                                            date.today().isoformat(),
                                                        ],
                                                        presets=date_range_water_years(),
                                                        dropdownType="modal",
                                                        valueFormat="YYYY-MM-DD",
                                                        maxDate=date.today().isoformat(),
                                                        minDate="2020-10-01",
                                                        withNativeLevelSelect=True,
                                                        fullWidth=True,
                                                        numberOfColumns=12,
                                                        styles={
                                                            # Presets on the top left
                                                            "datePickerRoot": {
                                                                "alignItems": "flex-start",
                                                            },
                                                            # 4x3 calendar grid
                                                            "levelsGroup": {
                                                                "display": "grid",
                                                                "gridTemplateColumns": "repeat(4, 1fr)",
                                                                "gap": "1.5rem",
                                                            },
                                                        },
                                                        modalProps={
                                                            "zIndex": 1200
                                                        },
                                                    ),
                                                    forceColorScheme="light",
                                                ),
                                            ],
                                            className="d-flex align-items-center",
                                        ),
                                        width="auto",
                                    ),
                                    dbc.Col(
                                        dbc.Checklist(
                                            id="snotel-metrics",
                                            options=[
                                                {
                                                    "label": "SWE",
                                                    "value": "swe",
                                                },
                                                {
                                                    "label": "Snow depth",
                                                    "value": "depth",
                                                },
                                            ],
                                            value=list(METRICS),
                                            inline=True,
                                        ),
                                        width="auto",
                                    ),
                                ],
                                className="mb-3",
                                align="center",
                            ),
                            dcc.Loading(
                                dcc.Graph(
                                    id="snotel-figure",
                                    config={"responsive": True},
                                ),
                                type="circle",
                            ),
                        ],
                        width=7,
                    ),
                ]
            ),
        ],
        fluid=True,
    )


@callback(
    Output("selected-snotel-stations", "data"),
    Input("snotel-station-dropdown", "value"),
    Input({"type": STATION_MARKER_TYPE, "index": ALL}, "n_clicks"),
    State("selected-snotel-stations", "data"),
)
def select_stations(
    dropdown_stations, _marker_clicks, selected_stations
) -> list:
    selected_stations = selected_stations or []

    if ctx.triggered_id == "snotel-station-dropdown":
        return dropdown_stations or []

    if isinstance(ctx.triggered_id, dict):
        station_id = ctx.triggered_id["index"]
        if station_id in selected_stations:
            return [
                selected_id
                for selected_id in selected_stations
                if selected_id != station_id
            ]
        return [*selected_stations, station_id]

    return selected_stations


@callback(
    Output("snotel-station-dropdown", "value"),
    Input("selected-snotel-stations", "data"),
    prevent_initial_call=True,
)
def update_station_dropdown(selected_stations) -> list:
    return selected_stations or []


@callback(
    Output({"type": STATION_MARKER_TYPE, "index": ALL}, "pathOptions"),
    Output({"type": STATION_MARKER_TYPE, "index": ALL}, "radius"),
    Input("selected-snotel-stations", "data"),
    State({"type": STATION_MARKER_TYPE, "index": ALL}, "id"),
)
def highlight_markers(selected_stations, marker_ids) -> tuple:
    selected_stations = set(selected_stations or [])
    path_options = []
    radii = []
    for marker_id in marker_ids:
        is_selected = marker_id["index"] in selected_stations
        path_options.append(marker_path_options(is_selected))
        radii.append(SELECTED_MARKER_RADIUS if is_selected else MARKER_RADIUS)
    return path_options, radii


@callback(
    Output("snotel-figure", "figure"),
    Input("selected-snotel-stations", "data"),
    Input("snotel-date-range", "value"),
    State("snotel-station-names", "data"),
    State("snotel-station-locations", "data"),
    State("snotel-metrics", "value"),
)
def update_snotel_figure(
    stations, date_range, station_names, station_locations, metrics
) -> dict:
    start_date, end_date = date_range or [None, None]
    try:
        figure = station_figure(
            stations or [],
            start_date,
            end_date,
            station_names or {},
            station_locations or {},
        )
    except SnotelApiError as error:
        figure = empty_figure(str(error))

    base_figure = figure.to_plotly_json()
    selected_metrics = set(metrics or [])
    traces = base_figure.get("data", [])

    if traces:
        for trace in traces:
            trace["visible"] = trace.get("meta") in selected_metrics
        base_figure["layout"]["yaxis"]["title"] = {
            "text": (
                f"{METRICS[next(iter(selected_metrics))][1]} (in)"
                if len(selected_metrics) == 1
                else "SWE / Depth (in)"
            )
        }
        base_figure["layout"]["annotations"] = (
            [SELECT_METRICS_MESSAGE] if not selected_metrics else []
        )
    return base_figure


@callback(
    Output("snotel-figure", "figure", allow_duplicate=True),
    Input("snotel-metrics", "value"),
    State("snotel-figure", "figure"),
    prevent_initial_call=True,
)
def update_snotel_metrics(metrics, figure) -> Patch:
    patch = Patch()
    traces = (figure or {}).get("data", [])
    if not traces:
        return patch

    selected_metrics = set(metrics or [])
    for index, trace in enumerate(traces):
        patch["data"][index]["visible"] = trace.get("meta") in selected_metrics
    patch["layout"]["yaxis"]["title"] = {
        "text": (
            f"{METRICS[next(iter(selected_metrics))][1]} (in)"
            if len(selected_metrics) == 1
            else "SWE / Depth (in)"
        )
    }
    patch["layout"]["annotations"] = (
        [SELECT_METRICS_MESSAGE] if not selected_metrics else []
    )
    return patch
