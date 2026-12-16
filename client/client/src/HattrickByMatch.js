import { useState } from "react";

export default function HattrickByMatch() {
  const [matchId, setMatchId] = useState("");
  const [rows, setRows] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const search = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    setRows(null);

    try {
      const res = await fetch(
        `http://localhost:8000/analytics/hattricks/${matchId.trim()}`
      );
      if (!res.ok) throw new Error(`Request failed (${res.status})`);
      const json = await res.json();
      setRows(json.data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <h3>Hat-tricks by match</h3>

      <form onSubmit={search}>
        <input
          type="number"
          min="1"
          placeholder="Match ID"
          value={matchId}
          onChange={(e) => setMatchId(e.target.value)}
          required
        />
        <button type="submit" disabled={loading}>
          {loading ? "Searching..." : "Search"}
        </button>
      </form>

      {error && <p>{error}</p>}
      {rows && rows.length === 0 && <p>No hat-tricks found for this match ID.</p>}

      {rows && rows.length > 0 && (
        <table>
          <thead>
            <tr>
              <th>Bowler</th>
              <th>Season</th>
              <th>Innings</th>
              <th>Over</th>
              <th>Delivery</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={`${r.player}-${r.innings}-${r.over}-${r.delivery}`}>
                <td>{r.player}</td>
                <td>{r.season}</td>
                <td>{r.innings}</td>
                <td>{r.over}</td>
                <td>{r.delivery}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}