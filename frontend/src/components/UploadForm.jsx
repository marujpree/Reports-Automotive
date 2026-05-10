import { useRef } from "react";
import styles from "./UploadForm.module.css";

export default function UploadForm({
  file,
  onFileChange,
  onSubmit,
  isLoading,
  threshold,
  onThresholdChange,
  dealerName,
  onDealerNameChange,
}) {
  const inputRef = useRef(null);

  function handleFileChange(e) {
    onFileChange(e.target.files[0] || null);
  }

  function handleSubmit(e) {
    e.preventDefault();
    if (file) onSubmit();
  }

  return (
    <form onSubmit={handleSubmit} className={styles.form}>
      <label className={styles.dropZone} onClick={() => inputRef.current?.click()}>
        <input
          ref={inputRef}
          type="file"
          accept=".csv"
          onChange={handleFileChange}
          className={styles.hiddenInput}
          disabled={isLoading}
        />
        <span className={styles.icon}>📄</span>
        {file ? (
          <span className={styles.fileName}>{file.name}</span>
        ) : (
          <span className={styles.placeholder}>Click to select a CSV file</span>
        )}
      </label>

      <div className={styles.fieldGroup}>
        <label className={styles.fieldLabel} htmlFor="threshold">
          Flag vehicles older than
        </label>
        <select
          id="threshold"
          className={styles.select}
          value={threshold}
          onChange={(e) => onThresholdChange(Number(e.target.value))}
          disabled={isLoading}
        >
          <option value={30}>30 days</option>
          <option value={60}>60 days</option>
          <option value={90}>90 days</option>
        </select>
      </div>

      <div className={styles.fieldGroup}>
        <label className={styles.fieldLabel} htmlFor="dealerName">
          Dealership Name <span style={{ fontWeight: 400, color: "#9ca3af" }}>(optional)</span>
        </label>
        <input
          id="dealerName"
          type="text"
          className={styles.textInput}
          placeholder="e.g. Sunrise Motors"
          value={dealerName}
          onChange={(e) => onDealerNameChange(e.target.value)}
          disabled={isLoading}
          maxLength={80}
        />
      </div>

      <button
        type="submit"
        className={styles.submitBtn}
        disabled={!file || isLoading}
      >
        {isLoading ? "Generating…" : "Generate Report"}
      </button>
    </form>
  );
}
