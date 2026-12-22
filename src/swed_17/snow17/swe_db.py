import ibm_db_dbi
import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.engine.default import DefaultDialect

from .s17_zonal_swe import S17ZonalSWE


class SweDB:
    """
    Class to interact with the Snow-17 DB
    """

    # SUFFIX in the segment names indiciate the type of record
    CALIBRATED = "_C"
    FORECASTED = "_F"

    class Query:
        ZONE_QUERY = (
            "SELECT segid, opid, cal_yr, mon, zday, swe "
            "FROM states_snow17 "
            "WHERE segid = :segid"
        )

    def __init__(self, connection_info: str) -> None:
        """
        Initialize the Informix connection details.

        Parameters
        ----------
        connection_info : str
            SQLAlchemy-style URL containing the database connection details.
        """
        connection_url = make_url(connection_info)
        self._connection_string = (
            f"DATABASE={connection_url.database};"
            f"HOSTNAME={connection_url.host};"
            f"PORT={connection_url.port};"
            f"PROTOCOL=TCPIP;"
            f"UID={connection_url.username};"
            f"PWD={connection_url.password};"
        )

    def query(
        self, query: str, dataframe: bool = True, **kwargs: object
    ) -> list | pd.DataFrame:
        """
        Execute a query for initialized connection string

        Parameters
        ----------
        query : str
            SQL query with optional parameters given via the kwargs
        dataframe : bool
            Return results as pandas dataframe (Default: True)

        Returns
        -------
        list or DataFrame
            Query result
        """
        compiled_query = text(query).compile(
            dialect=DefaultDialect(paramstyle="qmark")
        )
        parameters = tuple(kwargs[name] for name in compiled_query.positiontup)

        with (
            ibm_db_dbi.connect(self._connection_string, "", "") as connection,
            connection.cursor() as cursor,
        ):
            cursor.execute(compiled_query.string, parameters)
            rows = cursor.fetchall()

            if not dataframe:
                return rows

            columns = [column[0] for column in cursor.description]
            return pd.DataFrame.from_records(rows, columns=columns)

    def for_zone_calibrated(
        self, segid: str, opid: str = None, from_year: int = None
    ) -> pd.DataFrame:
        """
        Get calibrated SWE zone data

        Parameters
        ----------
        segid : str
            Snow-17 model segment name
        opid : str
            CBRFC zone name (Optional)
        from_year : int
            First year to start returning data for up to present

        Returns
        -------
        pd.DataFrame
            Zone data for all available years.
        """
        # The '_C' suffix indicates calibrated segment records
        segid = segid + self.CALIBRATED

        return self.for_zone(segid, opid, from_year)

    def for_zone_forecasted(
        self, segid: str, opid: str = None, from_year: int = None
    ) -> pd.DataFrame:
        """
        Get forecasted SWE zone data

        Parameters
        ----------
        segid : str
            Snow-17 model segment name
        opid : str
            CBRFC zone name (Optional)
        from_year : int
            First year to start returning data for up to present

        Returns
        -------
        pd.DataFrame
            Zone data for all available years.
        """
        # The '_F' suffix indicates forecasted segment records
        segid = segid + self.FORECASTED

        return self.for_zone(segid, opid, from_year)

    def for_zone(
        self, segid: str, opid: str = None, from_year: int = None
    ) -> pd.DataFrame:
        """
        Get SWE zone data

        Parameters
        ----------
        segid : str
            Snow-17 model segment name
        opid : str
            CBRFC zone name (Optional)
        from_year : int
            First year to start returning data for up to present

        Returns
        -------
        pd.DataFrame
            Zone data for all available years.
        """

        query = self.Query.ZONE_QUERY
        query_args = {'segid': segid}

        if opid is not None:
            query = query + " AND opid = :opid"
            query_args['opid'] = opid

        if from_year is not None:
            query = query + " AND cal_yr >= :cal_yr"
            query_args["cal_yr"] = from_year

        data = S17ZonalSWE.as_df(
            self.query(query, **query_args)
        )

        return data
