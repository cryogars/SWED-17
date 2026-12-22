from datetime import date

import pandas as pd
import plotly.graph_objects as go
from data.isnobal import station_series as isnobal_station_series
from data.snotel import SNOW_DEPTH, SWE, station_series
from plotly.colors import qualitative

METRICS = {
    "swe": (SWE, "SWE", "solid", "dot"),
    "depth": (SNOW_DEPTH, "Depth", "dash", "dashdot"),
}


def hover_values(series: pd.DataFrame, dates: pd.Series) -> list[str]:
    """
    Align formatted hover values to the supplied dates.

    Parameters
    ----------
    series
        Time series containing `date` and `value` columns.
    dates
        Dates at which values should be returned.

    Returns
    -------
    list[str]
        Formatted values aligned to `dates`.
    """
    values = series.set_index("date")["value"].reindex(dates)
    return [f"{value:.1f} in" if pd.notna(value) else "N/A" for value in values]


def hover_details(
    station_name: str,
    label: str,
    dates: pd.Series,
    observed: pd.DataFrame,
    modeled: pd.DataFrame,
) -> dict:
    """
    Build shared hover data for observed and modeled traces.

    Parameters
    ----------
    station_name
        Display name for the station.
    label
        Display name for the metric.
    dates
        Dates used by the current trace.
    observed
        Observed SNOTEL time series.
    modeled
        Modeled iSnobal time series.

    Returns
    -------
    dict
        Plotly `customdata` and `hovertemplate` properties.
    """
    return {
        "customdata": list(
            zip(
                hover_values(observed, dates),
                hover_values(modeled, dates),
            )
        ),
        "hovertemplate": (
            f"{station_name} - <b>{label}</b><br>"
            "Date: %{x|%Y-%m-%d}<br>"
            "SNOTEL: %{customdata[0]}<br>"
            "iSnobal: %{customdata[1]}<extra></extra>"
        ),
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
    stations, start_date, end_date, station_names, station_locations
) -> go.Figure:
    if not stations:
        return empty_figure("Select one or more stations to plot.")
    if not start_date or not end_date:
        return empty_figure("Select a start and end date.")
    if start_date > end_date:
        return empty_figure("The start date must be before the end date.")

    figure = go.Figure()
    has_data = False

    for station_index, station_id in enumerate(stations):
        color = qualitative.Safe[station_index % len(qualitative.Safe)]
        station_name = station_names[station_id]
        latitude, longitude, domain = station_locations[station_id]
        model_series = isnobal_station_series(
            domain, latitude, longitude, start_date, end_date
        )

        for metric in METRICS:
            variable, label, snotel_dash, isnobal_dash = METRICS[metric]
            series = station_series(station_id, variable, start_date, end_date)
            if series["value"].notna().any():
                has_data = True

            figure.add_trace(
                go.Scatter(
                    x=series["date"],
                    y=series["value"],
                    **hover_details(
                        station_name,
                        label,
                        series["date"],
                        series,
                        model_series[metric],
                    ),
                    meta=metric,
                    mode="lines",
                    connectgaps=False,
                    name=f"{station_name} - {label} (SNOTEL)",
                    line={"color": color, "dash": snotel_dash, "width": 2.5},
                ),
            )

            modeled = model_series[metric]
            if modeled["value"].notna().any():
                has_data = True
                figure.add_trace(
                    go.Scatter(
                        x=modeled["date"],
                        y=modeled["value"],
                        **hover_details(
                            station_name,
                            label,
                            modeled["date"],
                            series,
                            modeled,
                        ),
                        meta=metric,
                        mode="lines",
                        connectgaps=False,
                        name=f"{station_name} - {label} (iSnobal)",
                        line={
                            "color": color,
                            "dash": isnobal_dash,
                            "width": 2.5,
                        },
                    )
                )

    if not has_data:
        return empty_figure("No SNOTEL observations were returned.")

    figure.update_layout(
        height=650,
        template="plotly_white",
        hovermode="closest",
        hoverlabel={"bgcolor": "white", "font": {"color": "#212529"}},
        showlegend=True,
        legend={"orientation": "h", "y": -0.15},
        xaxis={
            "title": "Date",
            "showspikes": True,
            "spikemode": "across",
            "spikedash": "solid",
            "spikecolor": "#adb5bd",
            "spikethickness": 1,
        },
        yaxis={
            "title": "SWE / Depth (in)",
            "showspikes": True,
            "spikemode": "across",
            "spikedash": "solid",
            "spikecolor": "#adb5bd",
            "spikethickness": 1,
        },
        margin={"l": 65, "r": 25, "t": 65, "b": 110},
    )
    return figure
