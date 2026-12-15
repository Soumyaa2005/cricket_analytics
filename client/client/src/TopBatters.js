
import React, { useEffect, useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  ResponsiveContainer
} from "recharts";

function TopBatters({ matchType }) {
  const [data, setData] = useState([]);

  useEffect(() => {
    fetch(`http://localhost:8000/analytics/top-batters?match_type=${matchType}`)
      .then(res => res.json())
      .then(result => setData(result.data))
      .catch(console.error);
  }, [matchType]);

  return (
    <div style={{ marginTop: "40px" }}>
      <h2>Top 10 Run Scorers</h2>

      <ResponsiveContainer width="100%" height={400}>
        <BarChart
          data={data}
          layout="vertical"
          margin={{ left: 40, right: 30 }}
        >
          <CartesianGrid strokeDasharray="3 3" />

          <XAxis type="number" />
          <YAxis
            type="category"
            dataKey="player"
            width={120}
          />

          <Tooltip />
          <Bar dataKey="runs" fill="#4285F4" />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export default TopBatters;
