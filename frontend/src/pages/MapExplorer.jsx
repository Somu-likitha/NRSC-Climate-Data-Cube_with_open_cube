
import { useEffect, useState } from "react";
import axios from "axios";
import {
  MapContainer,
  TileLayer,
  useMapEvents,
  Marker,
  Popup,
} from "react-leaflet";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import {
  Map as MapIcon,
  Search,
  RefreshCw,
  Info,
  Activity,
} from "lucide-react";

const API = "http://127.0.0.1:8000";

const MEASUREMENT_LABELS = {
  zonal_wind: "Zonal Wind",
  zonal_wind_error: "Zonal Wind Error",
  meridional_wind: "Meridional Wind",
  meridional_wind_error: "Meridional Wind Error",
  zonal_wind_stress: "Zonal Wind Stress",
  meridional_wind_stress: "Meridional Wind Stress",
  wind_stress_curl: "Wind Stress Curl",
};

const MEASUREMENT_UNITS = {
  zonal_wind: "m/s",
  zonal_wind_error: "Normalized",
  meridional_wind: "m/s",
  meridional_wind_error: "Normalized",
  zonal_wind_stress: "N/m²",
  meridional_wind_stress: "N/m²",
  wind_stress_curl: "N/m³",
};

const markerIcon = new L.Icon({
  iconUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon.png",
  iconRetinaUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon-2x.png",
  shadowUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-shadow.png",
  iconSize: [25, 41],
  iconAnchor: [12, 41],
  popupAnchor: [1, -34],
  shadowSize: [41, 41],
});

function MapClickHandler({ onMapClick }) {
  useMapEvents({
    click(event) {
      onMapClick(event.latlng);
    },
  });

  return null;
}

export default function MapExplorer() {
  const [dates, setDates] = useState([]);
  const [measurements, setMeasurements] = useState([]);
  const [selectedDate, setSelectedDate] = useState("");
  const [selectedMeasurement, setSelectedMeasurement] =
    useState("zonal_wind");

  const [rasterUrl, setRasterUrl] = useState("");
  const [rasterLoading, setRasterLoading] = useState(false);
  const [rasterError, setRasterError] = useState("");

  const [point, setPoint] = useState(null);
  const [pointLoading, setPointLoading] = useState(false);
  const [pointError, setPointError] = useState("");
  const [configError, setConfigError] = useState("");

  // Load available dates and measurements from the backend.
  useEffect(() => {
    const loadConfig = async () => {
      try {
        const response = await axios.get(`${API}/api/config`);
        const availableDates = response.data.dates || [];
        const availableMeasurements = response.data.variables || [];

        setDates(availableDates);
        setMeasurements(availableMeasurements);

        if (availableDates.length > 0) {
          setSelectedDate(availableDates[availableDates.length - 1]);
        }

        if (
          availableMeasurements.length > 0 &&
          !availableMeasurements.includes("zonal_wind")
        ) {
          setSelectedMeasurement(availableMeasurements[0]);
        }

        setConfigError("");
      } catch (error) {
        setConfigError(
          error.response?.data?.detail ||
          "Could not load cube configuration. Check the backend."
        );
      }
    };

    loadConfig();
  }, []);

  // Load the selected raster chart.
  useEffect(() => {
    if (!selectedDate || !selectedMeasurement) return;

    let objectUrl = "";

    const loadRaster = async () => {
      setRasterLoading(true);
      setRasterError("");
      setPoint(null);

      try {
        const response = await axios.get(`${API}/api/raster`, {
          params: {
            date: selectedDate,
            measurement: selectedMeasurement,
          },
          responseType: "blob",
        });

        objectUrl = URL.createObjectURL(response.data);
        setRasterUrl(objectUrl);
      } catch (error) {
        setRasterUrl("");
        setRasterError(
          error.response?.data?.detail ||
          "Unable to load raster for this selection."
        );
      } finally {
        setRasterLoading(false);
      }
    };

    loadRaster();

    return () => {
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [selectedDate, selectedMeasurement]);

  // Query the selected geographic grid cell.
  const queryPoint = async (latlng) => {
    const latitude = latlng.lat;
    let longitude = latlng.lng;

    // Leaflet displays longitude from -180 to +180.
    // The source dataset uses longitude from 0 to 360.
    if (longitude < 0) {
      longitude += 360;
    }

    setPointLoading(true);
    setPointError("");
    setPoint(null);

    try {
      const response = await axios.get(`${API}/api/point-query`, {
        params: {
          latitude,
          longitude,
          date: selectedDate,
          measurement: selectedMeasurement,
        },
      });

      setPoint(response.data);
    } catch (error) {
      setPointError(
        error.response?.data?.detail ||
        "Unable to retrieve the selected grid-cell value."
      );
    } finally {
      setPointLoading(false);
    }
  };

  const refreshConfig = async () => {
    try {
      const response = await axios.get(`${API}/api/config`);
      const availableDates = response.data.dates || [];
      const availableMeasurements = response.data.variables || [];

      setDates(availableDates);
      setMeasurements(availableMeasurements);

      if (
        selectedDate &&
        !availableDates.includes(selectedDate) &&
        availableDates.length > 0
      ) {
        setSelectedDate(availableDates[availableDates.length - 1]);
      }

      setConfigError("");
    } catch (error) {
      setConfigError("Unable to refresh available datasets.");
    }
  };

  const measurementLabel =
    MEASUREMENT_LABELS[selectedMeasurement] || selectedMeasurement;

  return (
    <section className="map-explorer-page">
      <div className="map-page-heading">
        <div>
          <span className="map-eyebrow">GEOSPATIAL DATA EXPLORATION</span>
          <h2>SCATSAT Map Explorer</h2>
          <p>
            Explore daily ocean wind measurements and inspect individual
            geographic grid cells.
          </p>
        </div>

        <button
          className="map-refresh-button"
          onClick={refreshConfig}
          type="button"
        >
          <RefreshCw size={17} />
          Refresh datasets
        </button>
      </div>

      {configError && (
        <div className="map-error">
          <Info size={18} />
          {configError}
        </div>
      )}

      <div className="map-filter-panel">
        <div className="map-filter">
          <label htmlFor="map-date">Observation date</label>
          <select
            id="map-date"
            value={selectedDate}
            onChange={(event) => {
              setSelectedDate(event.target.value);
              setPoint(null);
            }}
            disabled={dates.length === 0}
          >
            {dates.map((date) => (
              <option key={date} value={date}>
                {date}
              </option>
            ))}
          </select>
        </div>

        <div className="map-filter">
          <label htmlFor="map-measurement">Measurement</label>
          <select
            id="map-measurement"
            value={selectedMeasurement}
            onChange={(event) => {
              setSelectedMeasurement(event.target.value);
              setPoint(null);
            }}
            disabled={measurements.length === 0}
          >
            {measurements.map((measurement) => (
              <option key={measurement} value={measurement}>
                {MEASUREMENT_LABELS[measurement] || measurement}
              </option>
            ))}
          </select>
        </div>

        <div className="map-filter-info">
          <Activity size={19} />
          <div>
            <span>Selected measurement</span>
            <strong>{measurementLabel}</strong>
          </div>
        </div>
      </div>

      <div className="map-content-grid">
        <div className="geographic-map-panel">
          <div className="map-panel-heading">
            <div>
              <h3><MapIcon size={19} /> Geographic Point Explorer</h3>
              <p>Click on the map to inspect a grid cell.</p>
            </div>
            <span className="map-live-label">INTERACTIVE</span>
          </div>

          <MapContainer
            center={[15, 75]}
            zoom={2}
            minZoom={2}
            scrollWheelZoom={true}
            worldCopyJump={true}
            className="leaflet-map"
          >
            <TileLayer
              attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            />

            <MapClickHandler onMapClick={queryPoint} />

            {point?.requested_location && (
              <Marker
                position={[
                  point.requested_location.latitude,
                  point.requested_location.longitude > 180
                    ? point.requested_location.longitude - 360
                    : point.requested_location.longitude,
                ]}
                icon={markerIcon}
              >
                <Popup>
                  <strong>{point.status === "success" ? "Grid cell value" : "No data"}</strong>
                  <br />
                  {point.status === "success"
                    ? `${point.value} ${point.units}`
                    : point.message}
                </Popup>
              </Marker>
            )}
          </MapContainer>

          <p className="map-instruction">
            Select a location on the map. The selected date and measurement
            will be used for the point query.
          </p>
        </div>

        <div className="point-details-panel">
          <h3><Search size={19} /> Point Inspection</h3>

          {!point && !pointLoading && !pointError && (
            <div className="point-empty">
              <MapIcon size={36} />
              <strong>No location selected</strong>
              <p>Click anywhere on the geographic map to inspect a location.</p>
            </div>
          )}

          {pointLoading && (
            <div className="point-empty">
              <RefreshCw size={28} className="map-spin" />
              <p>Retrieving grid-cell measurement...</p>
            </div>
          )}

          {pointError && (
            <div className="map-error">
              <Info size={18} />
              {pointError}
            </div>
          )}

          {point?.status === "success" && (
            <div className="point-result">
              <span className="point-result-label">MEASUREMENT VALUE</span>
              <strong className="point-value">
                {Number(point.value).toFixed(6)}
              </strong>
              <span>{point.units}</span>

              <div className="point-detail-row">
                <span>Measurement</span>
                <strong>{point.label}</strong>
              </div>
              <div className="point-detail-row">
                <span>Observation date</span>
                <strong>{point.date}</strong>
              </div>
              <div className="point-detail-row">
                <span>Requested latitude</span>
                <strong>{point.requested_location.latitude.toFixed(5)}°</strong>
              </div>
              <div className="point-detail-row">
                <span>Requested longitude</span>
                <strong>{point.requested_location.longitude.toFixed(5)}°</strong>
              </div>
              <div className="point-detail-row">
                <span>Grid row / column</span>
                <strong>
                  {point.grid_cell.row} / {point.grid_cell.column}
                </strong>
              </div>
              <div className="point-detail-row">
                <span>Grid-cell latitude</span>
                <strong>{point.grid_cell.latitude}°</strong>
              </div>
              <div className="point-detail-row">
                <span>Grid-cell longitude</span>
                <strong>{point.grid_cell.longitude}°</strong>
              </div>
            </div>
          )}

          {point?.status === "no_data" && (
            <div className="point-no-data">
              <Info size={25} />
              <strong>No valid data at this grid cell</strong>
              <p>{point.message}</p>
              <p>
                Row {point.grid_cell.row}, Column {point.grid_cell.column}
              </p>
            </div>
          )}
        </div>
      </div>

      <div className="raster-preview-panel">
        <div className="map-panel-heading">
          <div>
            <h3>Raster Visualization</h3>
            <p>
              Backend-generated raster chart for {measurementLabel} on{" "}
              {selectedDate || "the selected date"}.
            </p>
          </div>
        </div>

        {rasterLoading && (
          <div className="raster-message">
            <RefreshCw size={24} className="map-spin" />
            Generating raster visualization...
          </div>
        )}

        {rasterError && (
          <div className="map-error">
            <Info size={18} />
            {rasterError}
          </div>
        )}

        {rasterUrl && !rasterLoading && (
          <img
            className="raster-preview-image"
            src={rasterUrl}
            alt={`${measurementLabel} raster chart for ${selectedDate}`}
          />
        )}

        <p className="raster-note">
          This chart is returned by the backend as a PNG. It is displayed
          separately from the interactive basemap and is not a georeferenced
          map overlay.
        </p>
      </div>
    </section>
  );
}
