
import React, { useEffect, useState } from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer
} from "recharts";

function RunsBySeason({ matchType }) {
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const fetchRuns = async () => {
      try {
        setLoading(true);
        setError("");

        const response = await fetch(
          `http://127.0.0.1:8000/analytics/runs-by-season?match_type=${matchType}`
        );

        if (!response.ok) {
          throw new Error("Failed to fetch runs data");
        }

        const result = await response.json();
        setData(result.data);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    fetchRuns();
  }, [matchType]);

  if (loading) return <p>Loading runs data...</p>;
  if (error) return <p>{error}</p>;

  return (
    <div className="chart-container">
      <h2>Total Runs Across Seasons</h2>

      <ResponsiveContainer width="100%" height={350}>
        <LineChart
          data={data}
          margin={{ top: 20, right: 30, left: 20, bottom: 50 }}
        >
          <CartesianGrid strokeDasharray="3 3" />

          <XAxis
            dataKey="season"
            angle={-45}
            textAnchor="end"
            interval="preserveStartEnd"
            height={70}
          />

          <YAxis />

          <Tooltip />

          <Line
            type="monotone"
            dataKey="runs"
            stroke="#2563eb"
            strokeWidth={2}
            dot={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export default RunsBySeason;
