from fastapi import APIRouter, FastAPI, Query, HTTPException
from sqlalchemy import create_engine, text
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware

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
        "cleaned_deliveries" ,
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
        SELECT player_id, player_name, gender::text AS gender
        FROM players
        WHERE player_name ILIKE :pattern
        ORDER BY player_name
        LIMIT 10
    """)

    with engine.connect() as conn:
        rows = conn.execute(query, {"pattern": f"%{q}%"}).mappings().all()

    return [dict(row) for row in rows]


@app.get("/graph/{player_id}")
def player_graph(player_id: int, limit: int = Query(15, ge=1, le=50)):

    with engine.connect() as conn:

        player = conn.execute(text("""
            SELECT player_name AS name, gender::text AS gender
            FROM players
            WHERE player_id = :id
        """), {"id": player_id}).mappings().first()

        if player is None:
            raise HTTPException(404, "Player not found")

        params = {**player, "limit": limit}

        teams = conn.execute(text("""
            SELECT team, COUNT(DISTINCT match_id) AS matches
            FROM (
                SELECT batting_team AS team, match_id
                FROM cleaned_deliveries
                WHERE (striker = :name OR non_striker = :name)
                  AND gender::text = :gender
                UNION ALL
                SELECT bowling_team, match_id
                FROM cleaned_deliveries
                WHERE bowler = :name AND gender::text = :gender
            ) AS appearances
            GROUP BY team
        """), params).mappings().all()

        bowlers = conn.execute(text("""
            SELECT
                bowler,
                COUNT(*) FILTER (WHERE COALESCE(wides, 0) = 0) AS balls,
                SUM(runs_off_bat) AS runs,
                COUNT(*) FILTER (
                    WHERE player_dismissed = striker
                      AND wicket_type IN ('bowled', 'caught',
                          'caught and bowled', 'lbw', 'stumped', 'hit wicket')
                ) AS wickets
            FROM cleaned_deliveries
            WHERE striker = :name AND gender::text = :gender
            GROUP BY bowler
            ORDER BY balls DESC
            LIMIT :limit
        """), params).mappings().all()

    nodes = [{"id": "player", "name": player["name"], "type": "player"}]
    links = []

    for row in teams:
        node_id = f"team:{row['team']}"
        nodes.append({"id": node_id, "name": row["team"], "type": "team"})
        links.append({
            "source": "player",
            "target": node_id,
            "label": f"Played for: {row['matches']} matches",
        })

    for row in bowlers:
        node_id = f"bowler:{row['bowler']}"
        nodes.append({"id": node_id, "name": row["bowler"], "type": "bowler"})
        links.append({
            "source": "player",
            "target": node_id,
            "label": (
                f"Faced: {row['balls']} balls, {row['runs']} runs, "
                f"{row['wickets']} wickets"
            ),
        })

    return {"nodes": nodes, "links": links}

@app.on_event("shutdown")
def engine_dispose():
    engine.dispose()
