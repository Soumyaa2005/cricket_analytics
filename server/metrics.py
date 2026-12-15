
from fastapi import APIRouter
from sqlalchemy import text, create_engine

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

    with engine.connect() as conn:

        # Overall summary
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

        # Top 5 batters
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

        # Top 5 bowlers by wickets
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
