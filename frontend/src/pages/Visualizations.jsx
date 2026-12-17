
import { useEffect, useMemo, useState } from "react";
import axios from "axios";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from "recharts";

const API = "http://127.0.0.1:8000";

const styles = {
  page: { padding: "24px", color: "#1e293b" },
  heading: { fontSize: "26px", fontWeight: 700, marginBottom: "6px" },
  subtitle: { color: "#64748b", marginBottom: "24px" },
  cards: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))",
    gap: "16px",
    marginBottom: "24px",
  },
  card: {
    background: "#fff",
    border: "1px solid #e2e8f0",
    borderRadius: "12px",
    padding: "18px",
  },
  cardLabel: { color: "#64748b", fontSize: "13px", marginBottom: "8px" },
  cardValue: { fontSize: "25px", fontWeight: 700 },
  panel: {
    background: "#fff",
    border: "1px solid #e2e8f0",
    borderRadius: "12px",
    padding: "20px",
    marginBottom: "22px",
  },
  panelTitle: { fontSize: "17px", fontWeight: 650, marginBottom: "18px" },
  select: {
    padding: "10px 12px",
    border: "1px solid #cbd5e1",
    borderRadius: "8px",
    background: "#fff",
    minWidth: "240px",
    marginBottom: "20px",
  },
};

export default function Visualizations() {
 const [validation, setValidation] = useState(null);
const [selectedMeasurement, setSelectedMeasurement] = useState("");

const [startDate, setStartDate] = useState("");
const [endDate, setEndDate] = useState("");
const [appliedStartDate, setAppliedStartDate] = useState("");
const [appliedEndDate, setAppliedEndDate] = useState("");
const [dateError, setDateError] = useState("");

const [loading, setLoading] = useState(true);
const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    async function fetchValidation() {
      try {
        setLoading(true);
        setError("");

        const response = await axios.get(`${API}/api/validation`);

        if (!active) return;

        setValidation(response.data);

        if (response.data.validation_results?.length) {
        setSelectedMeasurement(
            response.data.validation_results[0].measurement
        );

        const availableDates =
            response.data.validation_results[0].daily_statistics.map(
            (day) => day.date
            );

        if (availableDates.length > 0) {
            const firstDate = availableDates[0];
            const lastDate = availableDates[availableDates.length - 1];

            setStartDate(firstDate);
            setEndDate(lastDate);
            setAppliedStartDate(firstDate);
            setAppliedEndDate(lastDate);
        }
        }
      } catch (err) {
        if (active) {
          setError(
            err.response?.data?.detail ||
            "Unable to load validation data. Check that the backend is running."
          );
        }
      } finally {
        if (active) setLoading(false);
      }
    }

    fetchValidation();

    return () => {
      active = false;
    };
  }, []);

  const selectedData = useMemo(() => {
    return validation?.validation_results?.find(
      (item) => item.measurement === selectedMeasurement
    );
  }, [validation, selectedMeasurement]);

  const allDailyStats = selectedData?.daily_statistics || [];

    const dailyStats = allDailyStats.filter(
    (day) =>
        day.date >= appliedStartDate &&
        day.date <= appliedEndDate
    );

  const averageCoverage = dailyStats.length
    ? dailyStats.reduce((sum, day) => sum + day.valid_percentage, 0) /
      dailyStats.length
    : 0;

  const latestDay = dailyStats[dailyStats.length - 1];

  const selectedWarnings = (validation?.quality_warnings || []).filter(
  (warning) =>
    warning.measurement === selectedMeasurement &&
    warning.date >= appliedStartDate &&
    warning.date <= appliedEndDate
);

  if (loading) {
    return <div style={styles.page}>Loading visualization data...</div>;
  }

  if (error) {
    return (
      <div style={styles.page}>
        <h2>Visualizations</h2>
        <p style={{ color: "#dc2626" }}>{error}</p>
      </div>
    );
  }

  if (!validation) {
    return <div style={styles.page}>No validation data available.</div>;
  }

  return (
    <div style={styles.page}>
      <h2 style={styles.heading}>Data Visualizations</h2>
      <p style={styles.subtitle}>
        Temporal analysis and data quality monitoring of SCATSAT ocean wind data.
      </p>

      <div style={styles.cards}>
        <div style={styles.card}>
          <div style={styles.cardLabel}>Indexed Datasets</div>
          <div style={styles.cardValue}>{validation.total_datasets}</div>
        </div>

        <div style={styles.card}>
          <div style={styles.cardLabel}>Measurements</div>
          <div style={styles.cardValue}>{validation.total_measurements}</div>
        </div>

        <div style={styles.card}>
          <div style={styles.cardLabel}>Date–Measurement Records</div>
          <div style={styles.cardValue}>
            {validation.total_date_measurement_combinations}
          </div>
        </div>

        <div style={styles.card}>
          <div style={styles.cardLabel}>Grid Cells per Date</div>
          <div style={styles.cardValue}>
            {validation.grid.cells_per_date.toLocaleString("en-IN")}
          </div>
        </div>
      </div>

      <div style={styles.panel}>
        <div style={styles.panelTitle}>Measurement Selection</div>

        <select
          style={styles.select}
          value={selectedMeasurement}
          onChange={(event) => setSelectedMeasurement(event.target.value)}
        >
          {validation.validation_results.map((item) => (
            <option key={item.measurement} value={item.measurement}>
              {item.label} ({item.measurement})
            </option>
          ))}
        </select>

        {selectedData && (
          <p style={{ color: "#64748b", fontSize: "13px" }}>
            Measurement: {selectedData.label} | Units: {selectedData.units}
          </p>
        )}
      </div>
        <div style={styles.panel}>
        <div style={styles.panelTitle}>Select Analysis Period</div>

        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            gap: "18px",
            alignItems: "end",
          }}
        >
          <div>
            <label
              style={{
                display: "block",
                fontSize: "13px",
                marginBottom: "7px",
                color: "#64748b",
              }}
            >
              Start Date
            </label>

            <input
              type="date"
              value={startDate}
              min={allDailyStats[0]?.date || ""}
              max={allDailyStats[allDailyStats.length - 1]?.date || ""}
              onChange={(event) => {
                setStartDate(event.target.value);
                setDateError("");
              }}
              style={styles.select}
            />
          </div>

          <div>
            <label
              style={{
                display: "block",
                fontSize: "13px",
                marginBottom: "7px",
                color: "#64748b",
              }}
            >
              End Date
            </label>

            <input
              type="date"
              value={endDate}
              min={allDailyStats[0]?.date || ""}
              max={allDailyStats[allDailyStats.length - 1]?.date || ""}
              onChange={(event) => {
                setEndDate(event.target.value);
                setDateError("");
              }}
              style={styles.select}
            />
          </div>

          <button
            onClick={() => {
              if (!startDate || !endDate) {
                setDateError("Please select both dates.");
                return;
              }

              if (startDate > endDate) {
                setDateError(
                  "End Date must be on or after Start Date."
                );
                return;
              }

              setAppliedStartDate(startDate);
              setAppliedEndDate(endDate);
              setDateError("");
            }}
            style={{
              padding: "11px 22px",
              background: "#0d9488",
              color: "#fff",
              border: "none",
              borderRadius: "8px",
              cursor: "pointer",
              fontWeight: 600,
              marginBottom: "20px",
            }}
          >
            Apply Filter
          </button>
        </div>

        {dateError && (
          <p style={{ color: "#dc2626", fontSize: "13px" }}>
            {dateError}
          </p>
        )}

        <p style={{ color: "#64748b", fontSize: "13px" }}>
          Selected period: {appliedStartDate || "—"} to{" "}
          {appliedEndDate || "—"}
        </p>

        {dailyStats.length === 0 && (
          <p style={{ color: "#dc2626" }}>
            No daily records are available for this period.
          </p>
        )}
      </div>
      {selectedData && (
        <>
          <div style={styles.cards}>
            <div style={styles.card}>
              <div style={styles.cardLabel}>Average Valid Coverage</div>
              <div style={styles.cardValue}>
                {averageCoverage.toFixed(2)}%
              </div>
            </div>

            <div style={styles.card}>
              <div style={styles.cardLabel}>Latest Valid Coverage</div>
              <div style={styles.cardValue}>
                {latestDay
                  ? `${latestDay.valid_percentage.toFixed(2)}%`
                  : "—"}
              </div>
            </div>

            <div style={styles.card}>
              <div style={styles.cardLabel}>Latest Valid Cells</div>
              <div style={styles.cardValue}>
                {latestDay
                  ? latestDay.valid_cells.toLocaleString("en-IN")
                  : "—"}
              </div>
            </div>

            <div style={styles.card}>
              <div style={styles.cardLabel}>Quality Warnings</div>
              <div style={styles.cardValue}>
                {selectedWarnings.length}
              </div>
            </div>
          </div>

          <div style={styles.panel}>
            <div style={styles.panelTitle}>
              Daily Data Coverage Trend
            </div>
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={dailyStats}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="date" />
                <YAxis domain={[0, 100]} unit="%" />
                <Tooltip />
                <Legend />
                <Line
                  type="monotone"
                  dataKey="valid_percentage"
                  name="Valid coverage"
                  stroke="#0d9488"
                  strokeWidth={3}
                  dot={{ r: 4 }}
                />
                <Line
                  type="monotone"
                  dataKey="missing_percentage"
                  name="Missing coverage"
                  stroke="#f59e0b"
                  strokeWidth={2}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>

          <div style={styles.panel}>
            <div style={styles.panelTitle}>
              Daily Mean Value Trend ({selectedData.units})
            </div>
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={dailyStats}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="date" />
                <YAxis />
                <Tooltip />
                <Legend />
                <Line
                  type="monotone"
                  dataKey="mean"
                  name="Daily mean"
                  stroke="#2563eb"
                  strokeWidth={3}
                  connectNulls
                />
              </LineChart>
            </ResponsiveContainer>
          </div>

          <div style={styles.panel}>
            <div style={styles.panelTitle}>
              Daily Minimum and Maximum Values ({selectedData.units})
            </div>
            <ResponsiveContainer width="100%" height={320}>
              <LineChart data={dailyStats}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="date" />
                <YAxis />
                <Tooltip />
                <Legend />
                <Line
                  type="monotone"
                  dataKey="minimum"
                  name="Minimum"
                  stroke="#dc2626"
                  strokeWidth={2}
                  connectNulls
                />
                <Line
                  type="monotone"
                  dataKey="maximum"
                  name="Maximum"
                  stroke="#16a34a"
                  strokeWidth={2}
                  connectNulls
                />
              </LineChart>
            </ResponsiveContainer>
          </div>

          <div style={styles.panel}>
            <div style={styles.panelTitle}>
              Valid and Missing Grid Cells by Date
            </div>
            <ResponsiveContainer width="100%" height={320}>
              <BarChart data={dailyStats}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="date" />
                <YAxis />
                <Tooltip />
                <Legend />
                <Bar
                  dataKey="valid_cells"
                  name="Valid cells"
                  fill="#0d9488"
                />
                <Bar
                  dataKey="missing_cells"
                  name="Missing cells"
                  fill="#f59e0b"
                />
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div style={styles.panel}>
            <div style={styles.panelTitle}>Daily Statistics</div>
            <div style={{ overflowX: "auto" }}>
              <table
                style={{
                  width: "100%",
                  borderCollapse: "collapse",
                  fontSize: "13px",
                  textAlign: "left",
                }}
              >
                <thead>
                  <tr>
                    {[
                      "Date",
                      "Valid %",
                      "Missing %",
                      "Valid Cells",
                      "Minimum",
                      "Maximum",
                      "Mean",
                    ].map((heading) => (
                      <th
                        key={heading}
                        style={{
                          padding: "12px",
                          borderBottom: "1px solid #e2e8f0",
                          whiteSpace: "nowrap",
                        }}
                      >
                        {heading}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {dailyStats.map((day) => (
                    <tr key={day.date}>
                      {[
                        day.date,
                        `${day.valid_percentage}%`,
                        `${day.missing_percentage}%`,
                        day.valid_cells.toLocaleString("en-IN"),
                        day.minimum?.toFixed(5) ?? "—",
                        day.maximum?.toFixed(5) ?? "—",
                        day.mean?.toFixed(5) ?? "—",
                      ].map((value, index) => (
                        <td
                          key={index}
                          style={{
                            padding: "12px",
                            borderBottom: "1px solid #f1f5f9",
                            whiteSpace: "nowrap",
                          }}
                        >
                          {value}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div style={styles.panel}>
            <div style={styles.panelTitle}>
              Quality Screening Warnings
            </div>

            <p style={{ fontSize: "12px", color: "#64748b" }}>
              {validation.warning_method}
            </p>

            {selectedWarnings.length === 0 ? (
              <p>No comparative screening warnings for this measurement.</p>
            ) : (
              selectedWarnings.map((warning, index) => (
                <div
                  key={`${warning.date}-${warning.metric}-${index}`}
                  style={{
                    padding: "12px",
                    marginTop: "10px",
                    borderRadius: "8px",
                    background: "#fff7ed",
                    border: "1px solid #fed7aa",
                  }}
                >
                  <strong>
                    {warning.date} — {warning.metric}
                  </strong>
                  <p style={{ margin: "6px 0" }}>
                    Value: {warning.value}
                  </p>
                  <p style={{ fontSize: "13px", margin: 0 }}>
                    {warning.warning}
                  </p>
                </div>
              ))
            )}
          </div>
        </>
      )}
    </div>
  );
}
