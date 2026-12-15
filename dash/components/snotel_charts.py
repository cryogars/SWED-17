from datetime import date

import plotly.graph_objects as go
from data.snotel import SNOW_DEPTH, SWE, station_series
from plotly.colors import qualitative

METRICS = {
    "swe": (SWE, "SWE", "solid"),
    "depth": (SNOW_DEPTH, "Depth", "dash"),
}


def water_year_start(today=None) -> date:
    today = today or date.today()
    start_year = today.year if today.month >= 10 else today.year - 1
    return date(start_year, 10, 1)


def empty_figure(message) -> go.Figure:
    figure = go.Figure()
    figure.add_annotation(
        text=message,
        x=0.5,
        y=0.5,
        xref="paper",
        yref="paper",
        showarrow=False,
        font={"size": 16},
    )
    figure.update_layout(
        height=650,
        template="plotly_white",
        xaxis={"visible": False},
        yaxis={"visible": False},
    )
    return figure


def station_figure(
    stations, start_date, end_date, station_names, metrics
) -> go.Figure:
    if not stations:
        return empty_figure("Select one or more stations to plot.")
    if not metrics:
        return empty_figure("Select SWE, snow depth, or both.")
    if not start_date or not end_date:
        return empty_figure("Select a start and end date.")
    if start_date > end_date:
        return empty_figure("The start date must be before the end date.")

    figure = go.Figure()
    has_data = False

    for station_index, station_id in enumerate(stations):
        color = qualitative.Safe[station_index % len(qualitative.Safe)]
        station_name = station_names[station_id]

        for metric in metrics:
            variable, label, dash_style = METRICS[metric]
            series = station_series(station_id, variable, start_date, end_date)
            if series["value"].notna().any():
                has_data = True

            figure.add_trace(
                go.Scatter(
                    x=series["date"],
                    y=series["value"],
                    mode="lines",
                    connectgaps=False,
                    name=f"{station_name} - {label}",
                    line={"color": color, "dash": dash_style, "width": 2.5},
                    hovertemplate="%{y:.1f} in",
                ),
            )

    if not has_data:
        return empty_figure("No SNOTEL observations were returned.")

    figure.update_layout(
        title=(
            "SNOTEL Snow Depth and SWE"
            if len(metrics) == 2
            else f"SNOTEL {METRICS[metrics[0]][1]}"
        ),
        height=650,
        template="plotly_white",
        hovermode="x unified",
        showlegend=True,
        legend={"orientation": "h", "y": -0.15},
        xaxis={"title": "Date"},
        yaxis={"title": "SWE / Depth (in)"}
        if len(metrics) == 2
        else {"title": f"{METRICS[metrics[0]][1]} (in)"},
        margin={"l": 65, "r": 25, "t": 65, "b": 110},
    )
    return figure
