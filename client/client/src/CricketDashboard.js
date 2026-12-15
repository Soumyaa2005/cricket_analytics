import React, { useEffect, useState } from "react";
 
function CricketDashboard() {
  const [type, setType] = useState("ALL");
  const [data, setData] = useState(null);
 
  useEffect(() => {
    fetch(`http://localhost:8000/metrics?match_type=${type}`)
      .then(res => res.json())
      .then(result => setData(result))
      .catch(console.error);
  }, [type]);
 
  return (
    <div style={{ padding: "30px", fontFamily: "Arial" }}>
      <h1>Cricket Analytics Dashboard</h1>
 
      <label>Match Type: </label>
      <select value={type} onChange={e => setType(e.target.value)}>
        <option value="ALL">All Formats</option>
        <option value="T20">T20</option>
        <option value="ODI">ODI</option>
        <option value="TEST">Test</option>
        <option value="IPL">IPL</option>
      </select>
 
      {!data ? <p>Loading...</p> : (
        <>
          <div style={{
            display: "flex",
            gap: "15px",
            flexWrap: "wrap",
            margin: "25px 0"
          }}>
            {[
              ["Total Matches", data.matches],
              ["Total Runs", data.runs],
              ["Total Wickets", data.wickets],
              ["Run Rate", data.run_rate]
            ].map(([label, value]) => (
              <div key={label} style={{
                padding: "20px",
                background: "#eaf1ff",
                borderRadius: "10px",
                minWidth: "150px"
              }}>
                <p>{label}</p>
                <h2>{Number(value).toLocaleString()}</h2>
              </div>
            ))}
          </div>
 
          <h2>Top 5 Run Scorers</h2>
          {data.top_batters.map(p => (
            <p key={p.player}>{p.player} — {p.runs} runs</p>
          ))}
 
          <h2>Top 5 Wicket Takers</h2>
          {data.top_bowlers.map(p => (
            <p key={p.player}>{p.player} — {p.wickets} wickets</p>
          ))}
        </>
      )}
    </div>
  );
}
 
export default CricketDashboard;