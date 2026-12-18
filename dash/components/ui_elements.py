import dash_mantine_components as dmc
from data.data_load import available_zones


def zone_dropdown():
    zones = available_zones()
    basin_values = [name for name in zones["Segment"].unique()]
    options = [
        {
            "label": f"{name[0:4]} - {zones[zones['Segment'] == name].iloc[0]['Description']}",
            "value": name,
        }
        for name in basin_values
    ]

    return [
        dmc.MantineProvider(
            dmc.Select(
                id="segment-dropdown",
                label="Select zone",
                data=options,
                clearable=True,
                searchable=True,
                nothingFoundMessage="No zones found",
                placeholder="Select a zone",
            )
        ),
    ]
