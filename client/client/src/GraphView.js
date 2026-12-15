import React, { useEffect, useRef, useState } from "react";
import ForceGraph2D from "react-force-graph-2d";

const API = "http://127.0.0.1:8000";
const COLORS = { player: "#7c3aed", team: "#0891b2", bowler: "#16a34a" };

function drawNode(node, ctx, scale) {
  ctx.beginPath();
  ctx.arc(node.x, node.y, node.type === "player" ? 8 : 5, 0, 2 * Math.PI);
  ctx.fillStyle = COLORS[node.type];
  ctx.fill();

  ctx.font = `${12 / scale}px Arial`;
  ctx.textAlign = "center";
  ctx.textBaseline = "top";
  ctx.fillStyle = "#1e293b";
  ctx.fillText(node.name, node.x, node.y + 9);
}

function GraphView() {

  const [search, setSearch] = useState("");
  const [players, setPlayers] = useState([]);
  const [graph, setGraph] = useState(null);
  const [error, setError] = useState("");
  const graphRef = useRef();

  // spread the nodes out so names don't overlap
  useEffect(() => {
    if (!graph) return;
    graphRef.current.d3Force("link").distance(110);
    graphRef.current.d3Force("charge").strength(-400);
    graphRef.current.d3ReheatSimulation();
  }, [graph]);

  // suggestions while typing
  useEffect(() => {

    if (search.length < 2) {
      setPlayers([]);
      return;
    }

    const timer = setTimeout(() => {
      fetch(`${API}/players?q=${encodeURIComponent(search)}`)
        .then((response) => response.json())
        .then(setPlayers)
        .catch(() => setError("Could not reach the backend"));
    }, 300);

    return () => clearTimeout(timer);

  }, [search]);

  const showGraph = (id) => {
    setPlayers([]);
    setError("");

    fetch(`${API}/graph/${id}`)
      .then((response) => {
        if (!response.ok) throw new Error("Could not load the graph");
        return response.json();
      })
      .then(setGraph)
      .catch((err) => setError(err.message));
  };

  return (
    <div style={{ padding: 30, fontFamily: "Arial, sans-serif" }}>

      <h1>Player Graph</h1>

      <input
        value={search}
        onChange={(event) => setSearch(event.target.value)}
        placeholder="Search a player, e.g. Kohli"
        style={{ padding: 10, width: 300 }}
      />

      {players.map((player) => (
        <div key={player.player_id}>
          <button
            onClick={() => showGraph(player.player_id)}
            style={{ width: 322, padding: 8, textAlign: "left" }}
          >
            {player.player_name} ({player.gender})
          </button>
        </div>
      ))}

      {error && <p style={{ color: "#ef4444" }}>{error}</p>}

      {graph && (
        <div style={{ border: "1px solid #e2e8f0", marginTop: 20 }}>
          <ForceGraph2D
            ref={graphRef}
            graphData={graph}
            width={window.innerWidth - 80}
            height={550}
            nodeCanvasObject={drawNode}
            linkLabel="label"
            linkWidth={1.5}
            cooldownTicks={200}
            onEngineStop={() => graphRef.current.zoomToFit(400, 60)}
          />
        </div>
      )}

    </div>
  );

}

export default GraphView;