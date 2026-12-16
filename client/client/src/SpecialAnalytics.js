import React, { useEffect, useState } from "react";
import HattrickByMatch from "./HattrickByMatch";

function SpecialAnalytics({ matchType }) {

  const [hattricks, setHattricks] = useState([]);
  const [bestOvers, setBestOvers] = useState([]);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {

    setLoading(true);
    setError("");

    Promise.all([
      fetch(`http://localhost:8000/analytics/hattricks?match_type=${matchType}`),
      fetch(`http://localhost:8000/analytics/batsman-best-over?match_type=${matchType}`)
    ])
      .then(async responses => {

        if (responses.some(response => !response.ok)) {
          throw new Error("Failed to fetch analytics");
        }

        return Promise.all(
          responses.map(response => response.json())
        );

      })
      .then(([hattrickData, overData]) => {

        setHattricks(hattrickData.data);
        setBestOvers(overData.data);

      })
      .catch(error => {
        setError(error.message);
      })
      .finally(() => {
        setLoading(false);
      });

  }, [matchType]);

  if (loading) {
    return <p>Loading special analytics...</p>;
  }

  if (error) {
    return <p>Error: {error}</p>;
  }

  return (

    <div style={{ marginTop: "40px" }}>

      <h2>Hat-trick Players</h2>

      {hattricks.length === 0 ? (

        <p>No hat-tricks found for this format.</p>

      ) : (

        <table border="1" cellPadding="10" width="100%">

          <thead>
            <tr>
              <th>Bowler</th>
              <th>Match ID</th>
              <th>Season</th>
              <th>Innings</th>
              <th>Over</th>
            </tr>
          </thead>

          <tbody>

            {hattricks.map((item, index) => (

              <tr key={index}>
                <td>{item.player}</td>
                <td>{item.match_id}</td>
                <td>{item.season}</td>
                <td>{item.innings}</td>
                <td>{item.over}</td>
              </tr>

            ))}

          </tbody>

        </table>

      )}

      <HattrickByMatch />

      <h2 style={{ marginTop: "40px" }}>
        Batsmen - Highest Scoring Over
      </h2>

      {bestOvers.length === 0 ? (

        <p>No batting data available.</p>

      ) : (

        <table border="1" cellPadding="10" width="100%">

          <thead>
            <tr>
              <th>Batsman</th>
              <th>Match ID</th>
              <th>Innings</th>
              <th>Over</th>
              <th>Runs Scored</th>
            </tr>
          </thead>

          <tbody>

            {bestOvers.map((item, index) => (

              <tr key={index}>
                <td>{item.player}</td>
                <td>{item.match_id}</td>
                <td>{item.innings}</td>
                <td>{item.over}</td>
                <td>{item.runs}</td>
              </tr>

            ))}

          </tbody>

        </table>

      )}

    </div>

  );

}

export default SpecialAnalytics;