import { useState } from "react";
import DownloadButton from "./components/DownloadButton.jsx";
import UploadForm from "./components/UploadForm.jsx";
import styles from "./App.module.css";

export default function App() {
  const [status, setStatus] = useState("idle"); // idle | uploading | done | error
  const [file, setFile] = useState(null);
  const [threshold, setThreshold] = useState(60);
  const [dealerName, setDealerName] = useState("");
  const [blobUrl, setBlobUrl] = useState(null);
  const [flaggedCsvUrl, setFlaggedCsvUrl] = useState(null);
  const [errorMsg, setErrorMsg] = useState("");

  async function handleSubmit() {
    setStatus("uploading");
    setBlobUrl(null);
    setFlaggedCsvUrl(null);
    setErrorMsg("");

    const makeFormData = () => {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("threshold", threshold);
      if (dealerName.trim()) fd.append("dealer_name", dealerName.trim());
      return fd;
    };

    try {
      const [reportResult, csvResult] = await Promise.allSettled([
        fetch("/api/report", { method: "POST", body: makeFormData() }),
        fetch("/api/flagged-csv", { method: "POST", body: makeFormData() }),
      ]);

      // PDF is required — fail hard if it errored
      if (reportResult.status === "rejected") {
        throw new Error("Network error generating report");
      }
      const reportRes = reportResult.value;
      if (!reportRes.ok) {
        const data = await reportRes.json().catch(() => ({}));
        throw new Error(data.error || `Server error (${reportRes.status})`);
      }
      const pdfBlob = await reportRes.blob();
      setBlobUrl(URL.createObjectURL(pdfBlob));

      // CSV is optional — don't block on failure
      if (csvResult.status === "fulfilled" && csvResult.value.ok) {
        const csvBlob = await csvResult.value.blob();
        setFlaggedCsvUrl(URL.createObjectURL(csvBlob));
      }

      setStatus("done");
    } catch (err) {
      setErrorMsg(err.message);
      setStatus("error");
    }
  }

  function handleReset() {
    if (blobUrl) URL.revokeObjectURL(blobUrl);
    if (flaggedCsvUrl) URL.revokeObjectURL(flaggedCsvUrl);
    setBlobUrl(null);
    setFlaggedCsvUrl(null);
    setFile(null);
    setErrorMsg("");
    setStatus("idle");
  }

  return (
    <div className={styles.container}>
      <header className={styles.header}>
        <h1 className={styles.title}>AutoReport</h1>
        <p className={styles.subtitle}>Upload a car inventory CSV — get back an instant PDF report.</p>
      </header>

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
          <p className={styles.status}>Generating report…</p>
        )}

        {status === "error" && (
          <div className={styles.error}>
            <strong>Error:</strong> {errorMsg}
            <button className={styles.resetBtn} onClick={handleReset}>Try again</button>
          </div>
        )}

        {status === "done" && blobUrl && (
          <div className={styles.success}>
            <DownloadButton blobUrl={blobUrl} />
            {flaggedCsvUrl && (
              <DownloadButton
                blobUrl={flaggedCsvUrl}
                filename="flagged_vehicles.csv"
                label="Download Flagged Vehicles (CSV)"
                autoDownload={false}
              />
            )}
            <button className={styles.resetBtn} onClick={handleReset}>Upload another</button>
          </div>
        )}
      </main>
    </div>
  );
}
