import { useState } from "react";
import DownloadButton from "./components/DownloadButton.jsx";
import ResultsDashboard from "./components/ResultsDashboard.jsx";
import UploadForm from "./components/UploadForm.jsx";
import styles from "./App.module.css";

export default function App() {
  const [status, setStatus] = useState("idle"); // idle | uploading | done | error
  const [file, setFile] = useState(null);
  const [threshold, setThreshold] = useState(60);
  const [dealerName, setDealerName] = useState("");
  const [blobUrl, setBlobUrl] = useState(null);
  const [flaggedCsvUrl, setFlaggedCsvUrl] = useState(null);
  const [stats, setStats] = useState(null);
  const [errorInfo, setErrorInfo] = useState(null); // { message, missing?, found? }

  async function handleSubmit() {
    setStatus("uploading");
    setBlobUrl(null);
    setFlaggedCsvUrl(null);
    setStats(null);
    setErrorInfo(null);

    const makeFormData = () => {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("threshold", threshold);
      if (dealerName.trim()) fd.append("dealer_name", dealerName.trim());
      return fd;
    };

    try {
      const [analyzeResult, reportResult, csvResult] = await Promise.allSettled([
        fetch("/api/analyze", { method: "POST", body: makeFormData() }),
        fetch("/api/report", { method: "POST", body: makeFormData() }),
        fetch("/api/flagged-csv", { method: "POST", body: makeFormData() }),
      ]);

      // Analyze JSON is the primary signal — fail hard if it errored.
      if (analyzeResult.status === "rejected") {
        throw { message: "Network error analyzing inventory" };
      }
      const analyzeRes = analyzeResult.value;
      if (!analyzeRes.ok) {
        const data = await analyzeRes.json().catch(() => ({}));
        throw {
          message: data.error || `Server error (${analyzeRes.status})`,
          missing: data.missing,
          found: data.found,
        };
      }
      const analyzeJson = await analyzeRes.json();
      setStats(analyzeJson);

      // PDF is best-effort — render dashboard even if it fails.
      if (reportResult.status === "fulfilled" && reportResult.value.ok) {
        const pdfBlob = await reportResult.value.blob();
        setBlobUrl(URL.createObjectURL(pdfBlob));
      }

      if (csvResult.status === "fulfilled" && csvResult.value.ok) {
        const csvBlob = await csvResult.value.blob();
        setFlaggedCsvUrl(URL.createObjectURL(csvBlob));
      }

      setStatus("done");
    } catch (err) {
      setErrorInfo({
        message: err.message || String(err),
        missing: err.missing,
        found: err.found,
      });
      setStatus("error");
    }
  }

  function handleReset() {
    if (blobUrl) URL.revokeObjectURL(blobUrl);
    if (flaggedCsvUrl) URL.revokeObjectURL(flaggedCsvUrl);
    setBlobUrl(null);
    setFlaggedCsvUrl(null);
    setStats(null);
    setFile(null);
    setErrorInfo(null);
    setStatus("idle");
  }

  const isDone = status === "done" && stats;

  return (
    <div className={isDone ? styles.containerWide : styles.container}>
      <header className={styles.header}>
        <h1 className={styles.title}>AutoReport</h1>
        <p className={styles.subtitle}>
          Visualize and interpret dealer inventory data with software fault detection and ML-based risk scoring.
        </p>
      </header>

      {!isDone && (
        <main className={styles.card}>
          <UploadForm
            file={file}
            onFileChange={setFile}
            onSubmit={handleSubmit}
            isLoading={status === "uploading"}
            threshold={threshold}
            onThresholdChange={setThreshold}
            dealerName={dealerName}
            onDealerNameChange={setDealerName}
          />

          {status === "uploading" && (
            <p className={styles.status}>Analyzing inventory…</p>
          )}

          {status === "error" && errorInfo && (
            <div className={styles.error}>
              <strong>Error:</strong> {errorInfo.message}
              {errorInfo.missing && errorInfo.missing.length > 0 && (
                <div style={{ marginTop: "0.5rem" }}>
                  <div>Your CSV is missing these required columns:</div>
                  <ul style={{ margin: "0.25rem 0 0.5rem 1.25rem" }}>
                    {errorInfo.missing.map((col) => (
                      <li key={col}><code>{col}</code></li>
                    ))}
                  </ul>
                  {errorInfo.found && errorInfo.found.length > 0 && (
                    <details style={{ fontSize: "0.85rem", color: "#6b7280" }}>
                      <summary>Columns we did find</summary>
                      <div style={{ marginTop: "0.25rem" }}>
                        {errorInfo.found.join(", ")}
                      </div>
                    </details>
                  )}
                </div>
              )}
              <button className={styles.resetBtn} onClick={handleReset}>Try again</button>
            </div>
          )}
        </main>
      )}

      {isDone && (
        <ResultsDashboard stats={stats}>
          {blobUrl && <DownloadButton blobUrl={blobUrl} />}
          {flaggedCsvUrl && (
            <DownloadButton
              blobUrl={flaggedCsvUrl}
              filename="flagged_vehicles.csv"
              label="Download Flagged Vehicles (CSV)"
              autoDownload={false}
            />
          )}
          <button className={styles.resetBtn} onClick={handleReset}>Upload another</button>
        </ResultsDashboard>
      )}
    </div>
  );
}
