
from fastapi import APIRouter, Query, HTTPException
from sqlalchemy import create_engine, text
from fastapi.encoders import jsonable_encoder

app = APIRouter()

DATABASE_URL = "postgresql+psycopg:///cricket_analytics"

engine = create_engine(DATABASE_URL)


@app.get("/preview_tables")
def preview_tables():

    tables = [
        "match_types",
        "matches",
        "teams",
        "players",
        "match_teams",
        "cleaned_deliveries",
        "venues"
    ]

    result = {}

    with engine.connect() as conn:

        for table in tables:

            query = text(f"""
                SELECT *
                FROM {table}
                LIMIT 5
            """)

            rows = conn.execute(query).mappings().all()

            result[table] = [dict(row) for row in rows]

    return jsonable_encoder(result)


@app.get("/players")
def search_players(q: str = Query(min_length=2)):

    query = text("""
        SELECT
            player_id,
            player_name,
            gender::text AS gender
        FROM players
        WHERE player_name ILIKE :pattern
        ORDER BY player_name
        LIMIT 10
    """)

    with engine.connect() as conn:

        rows = conn.execute(
            query,
            {"pattern": f"%{q}%"}
        ).mappings().all()

    return [dict(row) for row in rows]


@app.get("/graph/{player_id}")
def player_graph(
    player_id: int,
    limit: int = Query(15, ge=1, le=50)
):

    with engine.connect() as conn:

        # Get selected player's details
        player = conn.execute(text("""
            SELECT
                player_id,
                player_name AS name,
                gender::text AS gender
            FROM players
            WHERE player_id = :id
        """), {"id": player_id}).mappings().first()

        if player is None:
            raise HTTPException(
                status_code=404,
                detail="Player not found"
            )

        params = {
            "name": player["name"],
            "gender": player["gender"],
            "limit": limit
        }

        # Get teams played for
        teams = conn.execute(text("""
            SELECT
                team,
                COUNT(DISTINCT match_id) AS matches
            FROM (
                SELECT
                    batting_team AS team,
                    match_id
                FROM cleaned_deliveries
                WHERE
                    (striker = :name OR non_striker = :name)
                    AND gender::text = :gender

                UNION ALL

                SELECT
                    bowling_team AS team,
                    match_id
                FROM cleaned_deliveries
                WHERE
                    bowler = :name
                    AND gender::text = :gender

            ) AS appearances

            GROUP BY team
            ORDER BY matches DESC
        """), params).mappings().all()

        # Get top bowlers faced by this player
        # Also retrieve their actual player_id
        bowlers = conn.execute(text("""
            SELECT
                d.bowler,
                p.player_id,

                COUNT(*) FILTER (
                    WHERE COALESCE(d.wides, 0) = 0
                ) AS balls,

                COALESCE(SUM(d.runs_off_bat), 0) AS runs,

                COUNT(*) FILTER (
                    WHERE d.player_dismissed = d.striker
                    AND d.wicket_type IN (
                        'bowled',
                        'caught',
                        'caught and bowled',
                        'lbw',
                        'stumped',
                        'hit wicket'
                    )
                ) AS wickets

            FROM cleaned_deliveries d

            LEFT JOIN LATERAL (
                SELECT player_id
                FROM players
                WHERE player_name = d.bowler
                  AND gender::text = d.gender::text
                ORDER BY player_id
                LIMIT 1
            ) p ON TRUE

            WHERE
                d.striker = :name
                AND d.gender::text = :gender

            GROUP BY d.bowler, p.player_id

            ORDER BY balls DESC
            LIMIT :limit
        """), params).mappings().all()

    # Create the selected player's node
    nodes = [
        {
            "id": "player",
            "player_id": player["player_id"],
            "name": player["name"],
            "type": "player"
        }
    ]

    links = []

    # Create team nodes and relationships
    for row in teams:

        node_id = f"team:{row['team']}"

        nodes.append({
            "id": node_id,
            "name": row["team"],
            "type": "team"
        })

        links.append({
            "source": "player",
            "target": node_id,
            "label": f"Played for: {row['matches']} matches"
        })

    # Create bowler nodes and relationships
    for row in bowlers:

        node_id = f"bowler:{row['bowler']}"

        nodes.append({
            "id": node_id,
            "player_id": row["player_id"],
            "name": row["bowler"],
            "type": "bowler"
        })

        links.append({
            "source": "player",
            "target": node_id,
            "label": (
                f"Faced: {row['balls']} balls, "
                f"{row['runs']} runs, "
                f"{row['wickets']} wickets"
            )
        })

    return jsonable_encoder({
        "nodes": nodes,
        "links": links
    })


@app.on_event("shutdown")
def engine_dispose():
    engine.dispose()
