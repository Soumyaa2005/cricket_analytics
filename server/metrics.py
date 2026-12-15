import time

from fastapi import APIRouter
from sqlalchemy import text, create_engine

from logger import logger

router = APIRouter()

DATABASE_URL = "postgresql+psycopg:///cricket_analytics"

engine = create_engine(DATABASE_URL)


@router.get("/metrics")
def get_metrics(match_type: str = "ALL"):

    filter_condition = ""
    params = {}

    if match_type.upper() != "ALL":
        filter_condition = """
            WHERE UPPER(TRIM(match_type)) = :match_type
        """
        params["match_type"] = match_type.upper()

    # Start measuring all SQL queries
    total_query_start = time.perf_counter()

    with engine.connect() as conn:

        # Overall summary
        start_time = time.perf_counter()

        summary = conn.execute(text(f"""
            SELECT
                COUNT(DISTINCT match_id) AS matches,

                SUM(
                    COALESCE(runs_off_bat, 0) +
                    COALESCE(extras, 0)
                ) AS runs,

                COUNT(*) FILTER (
                    WHERE wicket_type IS NOT NULL
                    AND TRIM(wicket_type) <> ''
                ) AS wickets,

                COUNT(*) FILTER (
                    WHERE COALESCE(wides, 0) = 0
                    AND COALESCE(noballs, 0) = 0
                ) AS legal_balls

            FROM cleaned_deliveries
            {filter_condition}
        """), params).mappings().one()

        summary_time = time.perf_counter() - start_time

        logger.info(
            f"SQL Query: Overall Summary | "
            f"Match Type: {match_type} | "
            f"Execution Time: {summary_time:.4f} seconds"
        )

        # Top 5 batters
        start_time = time.perf_counter()

        batters = conn.execute(text(f"""
            SELECT
                striker,
                SUM(COALESCE(runs_off_bat, 0)) AS runs

            FROM cleaned_deliveries
            {filter_condition}

            GROUP BY striker
            ORDER BY runs DESC
            LIMIT 5
        """), params).mappings().all()

        batters_time = time.perf_counter() - start_time

        logger.info(
            f"SQL Query: Top 5 Batters | "
            f"Match Type: {match_type} | "
            f"Execution Time: {batters_time:.4f} seconds"
        )

        # Top 5 bowlers by wickets
        start_time = time.perf_counter()

        bowlers = conn.execute(text(f"""
            SELECT
                bowler,

                COUNT(*) FILTER (
                    WHERE LOWER(TRIM(wicket_type)) IN (
                        'bowled',
                        'caught',
                        'lbw',
                        'stumped',
                        'caught and bowled',
                        'hit wicket'
                    )
                ) AS wickets

            FROM cleaned_deliveries
            {filter_condition}

            GROUP BY bowler
            ORDER BY wickets DESC
            LIMIT 5
        """), params).mappings().all()

        bowlers_time = time.perf_counter() - start_time

        logger.info(
            f"SQL Query: Top 5 Bowlers | "
            f"Match Type: {match_type} | "
            f"Execution Time: {bowlers_time:.4f} seconds"
        )

    total_query_time = time.perf_counter() - total_query_start

    logger.info(
        f"Total SQL Execution Time: {total_query_time:.4f} seconds"
    )

    # Convert database values into Python values
    runs = float(summary["runs"] or 0)
    balls = int(summary["legal_balls"] or 0)

    return {
        "matches": summary["matches"],
        "runs": runs,
        "wickets": summary["wickets"],

        "run_rate": round(runs * 6 / balls, 2) if balls else 0,

        "top_batters": [
            {
                "player": r["striker"],
                "runs": int(r["runs"] or 0)
            }
            for r in batters
        ],

        "top_bowlers": [
            {
                "player": r["bowler"],
                "wickets": r["wickets"]
            }
            for r in bowlers
        ]
    }

@router.get("/analytics/runs-by-season")
def runs_by_season(match_type: str = "ALL"):

    filter_condition = ""
    params = {}

    if match_type.upper() != "ALL":
        filter_condition = """
            WHERE UPPER(TRIM(match_type)) = :match_type
        """
        params["match_type"] = match_type.upper()

    query = text(f"""
        SELECT
            season,
            SUM(
                COALESCE(runs_off_bat, 0) +
                COALESCE(extras, 0)
            ) AS total_runs

        FROM cleaned_deliveries

        {filter_condition}

        GROUP BY season
        ORDER BY season
    """)

    with engine.connect() as conn:
        result = conn.execute(query, params).mappings().all()

    return {
        "data": [
            {
                "season": str(row["season"]),
                "runs": int(row["total_runs"] or 0)
            }
            for row in result
        ]
    }

@router.get("/analytics/top-batters")
def top_batters(match_type: str = "ALL"):

    filter_condition = ""
    params = {}

    if match_type.upper() != "ALL":
        filter_condition = """
            AND UPPER(TRIM(match_type)) = :match_type
        """
        params["match_type"] = match_type.upper()

    query = text(f"""
        SELECT
            striker AS player,
            SUM(COALESCE(runs_off_bat, 0)) AS total_runs
        FROM cleaned_deliveries
        WHERE striker IS NOT NULL
        {filter_condition}
        GROUP BY striker
        ORDER BY total_runs DESC
        LIMIT 10
    """)

    with engine.connect() as conn:
        result = conn.execute(query, params).mappings().all()

    return {
        "data": [
            {
                "player": row["player"],
                "runs": int(row["total_runs"] or 0)
            }
            for row in result
        ]
    }

@router.get("/analytics/top-bowlers")
def top_bowlers(match_type: str = "ALL"):

    filter_condition = ""
    params = {}

    if match_type.upper() != "ALL":
        filter_condition = """
            AND UPPER(TRIM(match_type)) = :match_type
        """
        params["match_type"] = match_type.upper()

    query = text(f"""
        SELECT
            bowler AS player,
            COUNT(*) AS total_wickets
        FROM cleaned_deliveries
        WHERE wicket_type IS NOT NULL
          AND LOWER(TRIM(wicket_type)) NOT IN (
              'run out',
              'retired hurt',
              'retired out',
              'obstructing the field',
              'timed out'
          )
          AND bowler IS NOT NULL
        {filter_condition}
        GROUP BY bowler
        ORDER BY total_wickets DESC
        LIMIT 10
    """)

    with engine.connect() as conn:
        result = conn.execute(query, params).mappings().all()

    return {
        "data": [
            {
                "player": row["player"],
                "wickets": int(row["total_wickets"])
            }
            for row in result
        ]
    }

