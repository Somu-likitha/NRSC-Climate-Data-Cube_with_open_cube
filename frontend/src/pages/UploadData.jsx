
import { useState } from "react";
import axios from "axios";
import { Upload, File, X, CheckCircle, AlertCircle, Loader } from "lucide-react";

const API = "http://127.0.0.1:8000";

export default function UploadData() {
  const [selectedFiles, setSelectedFiles] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [results, setResults] = useState(null);
  const [error, setError] = useState("");

  const handleFileChange = (event) => {
    const files = Array.from(event.target.files || []);
    setSelectedFiles((previous) => [...previous, ...files]);
    setResults(null);
    setError("");
    event.target.value = "";
  };

  const removeFile = (index) => {
    setSelectedFiles((previous) =>
      previous.filter((_, fileIndex) => fileIndex !== index)
    );
  };

  const uploadFiles = async () => {
    if (selectedFiles.length === 0) {
      setError("Please select at least one NetCDF file.");
      return;
    }

    const invalidFiles = selectedFiles.filter(
      (file) => !file.name.toLowerCase().endsWith(".nc")
    );

    if (invalidFiles.length > 0) {
      setError("Only .nc files are accepted. Remove the invalid files first.");
      return;
    }

    const formData = new FormData();

    selectedFiles.forEach((file) => {
      formData.append("files", file);
    });

    setUploading(true);
    setProgress(0);
    setError("");
    setResults(null);

    try {
      const response = await axios.post(
        `${API}/api/upload-netcdf`,
        formData,
        {
          onUploadProgress: (event) => {
            if (event.total) {
              setProgress(
                Math.round((event.loaded * 100) / event.total)
              );
            }
          },
        }
      );

      setResults(response.data);
      setSelectedFiles([]);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        err.message ||
        "Upload failed. Check whether the backend is running."
      );
    } finally {
      setUploading(false);
    }
  };

  const formatSize = (bytes) => {
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  };

  return (
    <div className="upload-page">
      <div className="page-heading">
        <h1>Upload Data</h1>
        <p>
          Upload daily NRSC NICES SCATSAT Ocean Wind NetCDF datasets
          into the Climate Data Cube.
        </p>
      </div>

      <div className="upload-summary">
        <div>
          <span>Accepted format</span>
          <strong>NetCDF (.nc)</strong>
        </div>
        <div>
          <span>Maximum file size</span>
          <strong>500 MB per file</strong>
        </div>
        <div>
          <span>Measurements</span>
          <strong>7 variables</strong>
        </div>
      </div>

      <div className="upload-panel">
        <div className="upload-drop-area">
          <Upload size={42} />
          <h2>Select NetCDF files</h2>
          <p>
            Choose one or multiple daily .nc files for validation
            and ingestion.
          </p>

          <label className="upload-select-button">
            Browse files
            <input
              type="file"
              accept=".nc"
              multiple
              hidden
              onChange={handleFileChange}
              disabled={uploading}
            />
          </label>
        </div>

        {selectedFiles.length > 0 && (
          <div className="selected-files">
            <h3>Selected files ({selectedFiles.length})</h3>

            {selectedFiles.map((file, index) => (
              <div className="selected-file" key={`${file.name}-${index}`}>
                <File size={20} />
                <div className="selected-file-info">
                  <strong>{file.name}</strong>
                  <span>{formatSize(file.size)}</span>
                </div>

                <button
                  type="button"
                  onClick={() => removeFile(index)}
                  disabled={uploading}
                  aria-label={`Remove ${file.name}`}
                >
                  <X size={18} />
                </button>
              </div>
            ))}

            <button
              className="upload-submit-button"
              type="button"
              onClick={uploadFiles}
              disabled={uploading}
            >
              {uploading ? "Uploading and ingesting..." : "Start Upload & Ingestion"}
            </button>
          </div>
        )}

        {uploading && (
          <div className="upload-progress">
            <div className="progress-heading">
              <span>File transfer progress</span>
              <strong>{progress}%</strong>
            </div>
            <div className="progress-track">
              <div
                className="progress-fill"
                style={{ width: `${progress}%` }}
              />
            </div>
            <p>
              {progress < 100
                ? "Uploading files to the backend..."
                : "Upload transferred. Backend validation and ingestion are in progress."}
            </p>
            <p>
              Keep this page open until the ingestion results appear.
            </p>
          </div>
        )}

        {error && (
          <div className="upload-error">
            <AlertCircle size={20} />
            <span>{error}</span>
          </div>
        )}
      </div>

      {results && (
        <div className="ingestion-results">
          <h2>Ingestion Summary</h2>

          <div className="result-cards">
            <div>
              <span>Total files</span>
              <strong>{results.total_files}</strong>
            </div>
            <div>
              <span>Validated files</span>
              <strong>{results.validated_files}</strong>
            </div>
            <div>
              <span>Successfully ingested</span>
              <strong>{results.ingested_files}</strong>
            </div>
            <div>
              <span>Ingestion failed</span>
              <strong>{results.ingestion_failed_files}</strong>
            </div>
            <div>
              <span>Rejected files</span>
              <strong>{results.rejected_files}</strong>
            </div>
          </div>

          {results.results?.map((item, index) => (
            <div className="ingestion-item" key={`${item.filename}-${index}`}>
              <div className="ingestion-item-heading">
                {item.status === "ingested" ? (
                  <CheckCircle color="green" size={20} />
                ) : (
                  <AlertCircle color="red" size={20} />
                )}
                <strong>{item.filename}</strong>
                <span className={`status-${item.status}`}>
                  {item.status.replace("_", " ")}
                </span>
              </div>

              <p>{item.message}</p>

              {item.product_date && (
                <p>Product date: {item.product_date}</p>
              )}

              {item.dataset_id && (
                <p>Dataset ID: {item.dataset_id}</p>
              )}

              {item.variables && (
                <p>Measurements detected: {item.variables.length}</p>
              )}

              {item.stored_path && (
                <p>Preserved file: {item.stored_path}</p>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
