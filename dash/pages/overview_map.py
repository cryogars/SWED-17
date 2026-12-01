import json

import dash_bootstrap_components as dbc
import dash_leaflet as dl
from nb_paths import SWE_DB

import dash

dash.register_page(__name__, path="/overview_map", name="Overview Map", order=3)

QUERY = """
SELECT basin_name, ST_AsGeoJSON(geometry) AS geometry_json FROM isnobal_domains;
"""

STATION_QUERY = """
SELECT
    station_triplet, station_name, ST_Y(geometry) AS lat, ST_X(geometry) AS lon
FROM stations_in_basin
ORDER BY station_name;
"""


def load_polygons():
    with SWE_DB.query(QUERY) as results:
        rows = results.fetchall()

    polygons = []
    for name, geometry_json in rows:
        ring = json.loads(geometry_json)["coordinates"][0][0]
        positions = [[lat, lon] for lon, lat in ring]

        polygons.append(
            dl.Polygon(
                positions=positions,
                color="#d45b36",
                fillOpacity=0.18,
                children=dl.Popup(name),
            )
        )

    return polygons


def load_station_markers():
    with SWE_DB.query(STATION_QUERY) as results:
        rows = results.fetchall()

    markers = []
    for station_id, station_name, lat, lon in rows:
        markers.append(
            dl.CircleMarker(
                center=[lat, lon],
                radius=5,
                color="#235b8e",
                fillColor="#68a7d8",
                fillOpacity=0.75,
                weight=1,
                children=[dl.Tooltip(f"{station_id}: {station_name}")],
            )
        )

    return markers


def layout():
    return dbc.Container(
        dl.Map(
            [
                dl.TileLayer(
                    url="https://tile.openstreetmap.org/{z}/{x}/{y}.png",
                    attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
                ),
                *load_polygons(),
                *load_station_markers(),
            ],
            center=[38, -107],
            zoom=6,
            style={"width": "100%", "height": "78vh"},
        ),
        fluid=True,
    )