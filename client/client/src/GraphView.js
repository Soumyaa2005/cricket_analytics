
import React, { useEffect, useRef, useState } from "react";
import ForceGraph2D from "react-force-graph-2d";

const API = "http://127.0.0.1:8000";

const COLORS = {
  player: "#7c3aed",
  team: "#0891b2",
  bowler: "#16a34a"
};

function drawNode(node, ctx, scale) {
  const radius = node.type === "player" ? 8 : 5;

  ctx.beginPath();
  ctx.arc(node.x, node.y, radius, 0, 2 * Math.PI);

  ctx.fillStyle = COLORS[node.type] || "#64748b";
  ctx.fill();

  ctx.font = `${12 / scale}px Arial`;
  ctx.textAlign = "center";
  ctx.textBaseline = "top";
  ctx.fillStyle = "#1e293b";

  ctx.fillText(node.name, node.x, node.y + radius + 3);
}

function drawNodePointer(node, color, ctx) {
  ctx.fillStyle = color;

  ctx.beginPath();
  ctx.arc(
    node.x,
    node.y,
    node.type === "player" || node.type === "bowler" ? 12 : 8,
    0,
    2 * Math.PI
  );

  ctx.fill();
}

function GraphView() {
  const [search, setSearch] = useState("");
  const [players, setPlayers] = useState([]);
  const [graph, setGraph] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [selectedPlayer, setSelectedPlayer] = useState("");

  const [dimensions, setDimensions] = useState({
    width: 0,
    height: 550
  });

  const graphRef = useRef(null);
  const containerRef = useRef(null);

  // Measure graph container
  useEffect(() => {
    if (!containerRef.current) return;

    const observer = new ResizeObserver((entries) => {
      const width = Math.floor(entries[0].contentRect.width);

      setDimensions({
        width,
        height: 550
      });
    });

    observer.observe(containerRef.current);

    return () => observer.disconnect();
  }, []);

  // Search players
  useEffect(() => {
    if (search.length < 2) {
      setPlayers([]);
      return;
    }

    const controller = new AbortController();

    const timer = setTimeout(() => {
      fetch(`${API}/players?q=${encodeURIComponent(search)}`, {
        signal: controller.signal
      })
        .then((response) => {
          if (!response.ok) {
            throw new Error("Could not search players");
          }

          return response.json();
        })
        .then((data) => {
          setPlayers(data);
          setError("");
        })
        .catch((err) => {
          if (err.name !== "AbortError") {
            setError(err.message);
          }
        });
    }, 300);

    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [search]);

  // Load player's graph
  const showGraph = async (id, name = "") => {
    setPlayers([]);
    setSearch("");
    setError("");
    setLoading(true);
    setGraph(null);
    setSelectedPlayer(name || "Selected Player");

    try {
      const response = await fetch(`${API}/graph/${id}`);

      if (!response.ok) {
        throw new Error(`Could not load graph (${response.status})`);
      }

      const data = await response.json();

      if (!Array.isArray(data.nodes) || !Array.isArray(data.links)) {
        throw new Error("Invalid graph response");
      }

      console.log("Graph data:", data);

      setGraph(data);
      setSelectedPlayer(name || "Selected Player");

    } catch (err) {
      console.error("Graph loading error:", err);
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  // Click player or bowler node
  const handleNodeClick = (node) => {
    if (
      (node.type === "player" || node.type === "bowler") &&
      node.player_id != null
    ) {
      showGraph(node.player_id, node.name);
    }
  };

  // Configure graph forces and fit graph
  useEffect(() => {
    if (!graph || !graphRef.current) return;

    const fg = graphRef.current;

    fg.d3Force("link").distance(110);
    fg.d3Force("charge").strength(-400);
    fg.d3ReheatSimulation();

  }, [graph]);

  // Zoom in
  const zoomIn = () => {
    if (!graphRef.current) return;

    const currentZoom = graphRef.current.zoom();

    graphRef.current.zoom(
      Math.min(currentZoom * 1.3, 8),
      200
    );
  };

  // Zoom out
  const zoomOut = () => {
    if (!graphRef.current) return;

    const currentZoom = graphRef.current.zoom();

    graphRef.current.zoom(
      Math.max(currentZoom / 1.3, 0.3),
      200
    );
  };

  return (
    <div
      style={{
        width: "100%",
        minWidth: 0,
        padding: 20,
        boxSizing: "border-box",
        fontFamily: "Arial, sans-serif"
      }}
    >
      <h1>Player Graph</h1>

      {/* Search */}
      <input
        value={search}
        onChange={(event) => {
          setSearch(event.target.value);
          setError("");
        }}
        placeholder="Search a player, e.g. Dhoni"
        style={{
          padding: 10,
          width: 300,
          maxWidth: "100%",
          boxSizing: "border-box"
        }}
      />

      {/* Suggestions */}
      {players.length > 0 && (
        <div
          style={{
            width: 300,
            maxWidth: "100%",
            marginTop: 5,
            border: "1px solid #e2e8f0",
            borderRadius: 5,
            overflow: "hidden"
          }}
        >
          {players.map((player) => (
            <button
              key={player.player_id}
              onClick={() =>
                showGraph(player.player_id, player.player_name)
              }
              style={{
                display: "block",
                width: "100%",
                padding: 12,
                textAlign: "left",
                background: "#ffffff",
                color: "#1e293b",
                border: "none",
                borderBottom: "1px solid #eee",
                cursor: "pointer"
              }}
            >
              {player.player_name} ({player.gender})
            </button>
          ))}
        </div>
      )}

      {loading && (
        <p style={{ color: "#64748b" }}>
          Loading {selectedPlayer || "player"}'s graph...
        </p>
      )}

      {error && (
        <p style={{ color: "#ef4444" }}>
          {error}
        </p>
      )}

      {graph && (
        <>
          <h3 style={{ color: "#334155" }}>
            Network: {selectedPlayer}
          </h3>

          <p style={{ color: "#64748b", fontSize: 13 }}>
            Click a purple or green player node to explore their network.
          </p>
        </>
      )}

      {/* Keep container mounted for ResizeObserver */}
      <div
        ref={containerRef}
        style={{
          position: "relative",
          width: "100%",
          minWidth: 0,
          height: 550,
          marginTop: 15,
          border: "1px solid #e2e8f0",
          borderRadius: 6,
          overflow: "hidden",
          background: "#ffffff",
          boxSizing: "border-box"
        }}
      >
        {/* Zoom Controls */}
        <div
          style={{
            position: "absolute",
            top: 15,
            right: 15,
            zIndex: 10,
            display: "flex",
            flexDirection: "column",
            gap: 8
          }}
        >
          <button onClick={zoomIn} style={zoomButtonStyle}>
            +
          </button>

          <button onClick={zoomOut} style={zoomButtonStyle}>
            −
          </button>
        </div>

        {/* Graph */}
        {graph && dimensions.width > 0 && (
          <ForceGraph2D
            ref={graphRef}
            graphData={graph}
            width={dimensions.width}
            height={dimensions.height}
            nodeCanvasObject={drawNode}
            nodePointerAreaPaint={drawNodePointer}
            linkLabel="label"
            linkWidth={1.5}
            linkColor={() => "#cbd5e1"}
            cooldownTicks={200}
            enableZoomInteraction={false}
            minZoom={0.3}
            maxZoom={8}
            onNodeClick={handleNodeClick}
            onEngineStop={() => {
              graphRef.current?.zoomToFit(400, 60);
            }}
          />
        )}

        {!graph && !loading && (
          <div
            style={{
              height: "100%",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              color: "#94a3b8"
            }}
          >
            Search and select a player to view their graph.
          </div>
        )}
      </div>
    </div>
  );
}

const zoomButtonStyle = {
  width: 40,
  height: 40,
  fontSize: 26,
  fontWeight: "bold",
  background: "#ffffff",
  color: "#1e293b",
  border: "1px solid #cbd5e1",
  borderRadius: 6,
  cursor: "pointer",
  boxShadow: "0 2px 5px rgba(0,0,0,0.12)"
};

export default GraphView;
