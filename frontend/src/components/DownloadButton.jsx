import { useEffect, useRef } from "react";
import styles from "./DownloadButton.module.css";

export default function DownloadButton({
  blobUrl,
  filename = "report.pdf",
  label = "Download Report (PDF)",
  autoDownload = true,
}) {
  const linkRef = useRef(null);

  // Auto-trigger download when the component mounts (only if autoDownload is true)
  useEffect(() => {
    if (autoDownload) {
      linkRef.current?.click();
    }
  }, [autoDownload]);

  return (
    <a
      ref={linkRef}
      href={blobUrl}
      download={filename}
      className={styles.link}
    >
      {label}
    </a>
  );
}
