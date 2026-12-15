import React, { useEffect, useState } from "react";
import "./TablePreview.css";

function TablePreview() {

  const [tables, setTables] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {

    fetch("http://127.0.0.1:8000/preview_tables")

      .then((response) => {
        if (!response.ok) {
          throw new Error("Failed to fetch table data");
        }

        return response.json();
      })

      .then((data) => {
        setTables(data);
        setLoading(false);
      })

      .catch((err) => {
        setError(err.message);
        setLoading(false);
      });

  }, []);

  if (loading) {
    return <div className="loading">Loading tables...</div>;
  }

  if (error) {
    return <div className="error">{error}</div>;
  }

  return (

    <div className="preview-container">

      <h1>Database Table Preview</h1>

      <p className="subtitle">
        Preview of the top 5 distinct rows from each table
      </p>

      {Object.entries(tables).map(([tableName, rows]) => {

        const columns = rows.length > 0
          ? Object.keys(rows[0])
          : [];

        return (

          <div className="table-card" key={tableName}>

            <div className="table-header">

              <h2>
                {tableName.replaceAll("_", " ").toUpperCase()}
              </h2>

              <span>{rows.length} rows</span>

            </div>

            {rows.length === 0 ? (

              <p className="empty">No records found.</p>

            ) : (

              <div className="table-wrapper">

                <table>

                  <thead>
                    <tr>
                      {columns.map((column) => (
                        <th key={column}>{column}</th>
                      ))}
                    </tr>
                  </thead>

                  <tbody>

                    {rows.map((row, index) => (

                      <tr key={index}>

                        {columns.map((column) => (

                          <td key={column}>

                            {row[column] === null ? (
                              <span className="null-value">
                                NULL
                              </span>
                            ) : (
                              String(row[column])
                            )}

                          </td>

                        ))}

                      </tr>

                    ))}

                  </tbody>

                </table>

              </div>

            )}

          </div>

        );

      })}

    </div>

  );

}

export default TablePreview;

