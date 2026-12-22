from functools import lru_cache

import pandas as pd
import requests

REST_API = "https://wcc.sc.egov.usda.gov/awdbRestApi/services/v1/data"
SWE = "WTEQ"
SNOW_DEPTH = "SNWD"


class SnotelApiError(RuntimeError):
    pass


def _request_params(
    station_triplet: str, variable: str, start_date: str, end_date: str
) -> dict:
    return {
        "duration": "DAILY",
        "periodRef": "END",
        "centralTendencyType": "NONE",
        "returnFlags": "false",
        "returnOriginalValues": "false",
        "returnSuspectData": "false",
        "beginDate": start_date,
        "endDate": end_date,
        "stationTriplets": [station_triplet],
        "elements": variable,
    }


@lru_cache(maxsize=256)
def _cached_station_series(
    station_triplet: str, variable: str, start_date: str, end_date: str
) -> tuple:
    if variable not in {SWE, SNOW_DEPTH}:
        raise ValueError(f"Unsupported SNOTEL variable: {variable}")

    request_params = _request_params(
        station_triplet, variable, start_date, end_date
    )
    for attempt in range(2):
        try:
            response = requests.get(
                REST_API,
                params=request_params,
                timeout=30,
            )
            response.raise_for_status()
            payload = response.json()
            break
        except (requests.RequestException, ValueError) as error:
            if attempt == 1:
                raise SnotelApiError(
                    f"Unable to load {variable} for station {station_triplet}."
                ) from error

    if not payload:
        return ()

    try:
        values = payload[0]["data"][0]["values"]
    except (IndexError, KeyError, TypeError) as error:
        raise SnotelApiError(
            f"The SNOTEL response for station {station_triplet} was invalid."
        ) from error

    return tuple((entry["date"], entry.get("value")) for entry in values)


def station_series(
    station_triplet: str, variable: str, start_date: str, end_date: str
) -> pd.DataFrame:
    rows = _cached_station_series(
        station_triplet, variable, start_date, end_date
    )
    data = pd.DataFrame(
        {
            "date": [row[0] for row in rows],
            "value": [row[1] for row in rows],
        }
    )
    data["date"] = pd.to_datetime(data["date"], errors="coerce")
    data["value"] = pd.to_numeric(data["value"], errors="coerce")
    return data.dropna(subset=["date"]).sort_values("date")
