
import React, { useEffect, useState } from "react";

import RunsBySeason from "./RunsBySeason";
import TopBatters from "./TopBatters";
import TopBowlers from "./TopBowlers";
import SpecialAnalytics from "./SpecialAnalytics";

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

      {!data ? (
        <p>Loading...</p>
      ) : (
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
      )}

      <RunsBySeason matchType={type} />

      <TopBatters matchType={type} />

      <TopBowlers matchType={type} />

      <SpecialAnalytics matchType={type} />
      

    </div>
  );
}

export default CricketDashboard;
