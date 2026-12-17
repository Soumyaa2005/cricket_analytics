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

def match_type_filter(match_type: str):
    if match_type.upper() == "ALL":
        return "", "", {}

    join = """
        JOIN matches m ON m.match_id = d.match_id
        JOIN match_types mt ON mt.match_type_id = m.match_type_id
    """
    condition = "AND UPPER(TRIM(mt.match_type)) = :match_type"
    return join, condition, {"match_type": match_type.upper()}


@router.get("/analytics/hattricks")
def hattricks(match_type: str = "ALL"):

    join, condition, params = match_type_filter(match_type)

    query = text(f"""
        WITH deliveries AS (
            SELECT
                d.match_id,
                d.innings,
                d.season,
                d.over_no,
                d.delivery_in_over,
                d.bowler,

                CASE
                    WHEN LOWER(TRIM(d.wicket_type)) IN (
                        'bowled',
                        'caught',
                        'lbw',
                        'stumped',
                        'caught and bowled',
                        'hit wicket'
                    )
                    THEN 1
                    ELSE 0
                END AS wicket_flag

            FROM cleaned_deliveries d
            {join}
            WHERE d.bowler IS NOT NULL
            {condition}
        ),

        wicket_sequence AS (
            SELECT
                *,

                LAG(wicket_flag, 1) OVER w AS previous_wicket,
                LAG(wicket_flag, 2) OVER w AS second_previous_wicket

            FROM deliveries

            WINDOW w AS (
                PARTITION BY match_id, innings, bowler
                ORDER BY over_no, delivery_in_over
            )
        )

        SELECT
            bowler,
            match_id,
            innings,
            season,
            over_no,
            delivery_in_over

        FROM wicket_sequence

        WHERE wicket_flag = 1
          AND previous_wicket = 1
          AND second_previous_wicket = 1

        ORDER BY season, innings, over_no, delivery_in_over

        limit 10
    """)

    with engine.connect() as conn:
        result = conn.execute(query, params).mappings().all()

    return {
        "data": [
            {
                "player": row["bowler"],
                "match_id": row["match_id"],
                "innings": row["innings"],
                "season": str(row["season"]),
                "over": row["over_no"],
                "delivery": row["delivery_in_over"]
            }
            for row in result
        ]
    }

@router.get("/analytics/batsman-best-over")
def batsman_best_over(match_type: str = "ALL"):
    join, condition, params = match_type_filter(match_type)

    query = text(f"""
        WITH over_runs AS (
            SELECT
                d.striker AS player,
                d.gender,
                d.match_id,
                d.innings,
                d.over_no,
                SUM(COALESCE(d.runs_off_bat, 0)) AS total_runs
            FROM cleaned_deliveries d
            {join}
            WHERE d.striker IS NOT NULL
            {condition}
            GROUP BY d.striker, d.gender, d.match_id, d.innings, d.over_no
        ),
        best_overs AS (
            SELECT DISTINCT ON (player, gender)
                player, gender, match_id, innings, over_no, total_runs
            FROM over_runs
            ORDER BY player, gender, total_runs DESC, match_id, innings, over_no
        )
        SELECT player, gender, match_id, innings, over_no, total_runs
        FROM best_overs
        ORDER BY total_runs DESC, player
        LIMIT 10
    """)

    with engine.connect() as conn:
        result = conn.execute(query, params).mappings().all()

    return {
        "data": [
            {
                "player": row["player"],
                "gender": row["gender"],
                "match_id": row["match_id"],
                "innings": row["innings"],
                "over": row["over_no"],
                "runs": int(row["total_runs"] or 0)
            }
            for row in result
        ]
    }

# HATTRICKS BY MATCH ID

@router.get("/analytics/hattricks/{match_id}")
def hattricks_by_match(match_id: int):

    query = text("""
        WITH deliveries AS (

            SELECT
                match_id,
                innings,
                season,
                over_no,
                delivery_in_over,
                bowler,

                CASE
                    WHEN LOWER(TRIM(wicket_type)) IN (
                        'bowled',
                        'caught',
                        'lbw',
                        'stumped',
                        'caught and bowled',
                        'hit wicket'
                    )
                    THEN 1
                    ELSE 0
                END AS wicket_flag

            FROM cleaned_deliveries

            WHERE match_id = :match_id
              AND bowler IS NOT NULL
        ),

        wicket_sequence AS (

            SELECT
                *,

                LAG(wicket_flag, 1) OVER w
                    AS previous_wicket,

                LAG(wicket_flag, 2) OVER w
                    AS second_previous_wicket

            FROM deliveries

            WINDOW w AS (
                PARTITION BY match_id, innings, bowler
                ORDER BY over_no, delivery_in_over
            )
        )

        SELECT
            bowler,
            match_id,
            innings,
            season,
            over_no,
            delivery_in_over

        FROM wicket_sequence

        WHERE wicket_flag = 1
          AND previous_wicket = 1
          AND second_previous_wicket = 1

        ORDER BY innings, over_no, delivery_in_over
    """)

    with engine.connect() as conn:

        result = conn.execute(
            query,
            {"match_id": match_id}
        ).mappings().all()

    return {
        "data": [
            {
                "player": row["bowler"],
                "match_id": row["match_id"],
                "season": str(row["season"]),
                "innings": row["innings"],
                "over": row["over_no"],
                "delivery": row["delivery_in_over"]
            }
            for row in result
        ]
    }
