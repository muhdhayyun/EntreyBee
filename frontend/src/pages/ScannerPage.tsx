import { BrowserMultiFormatReader, IScannerControls } from "@zxing/browser";
import { useEffect, useMemo, useRef, useState } from "react";
import { getLastScans, postCheckin } from "../api";
import type { CheckinResponse } from "../types";

type LocalScan = {
  studentId: string;
  status: string;
  timestamp: string | null;
};

function statusText(result: CheckinResponse): string {
  if (result.status === "checked_in") {
    return `Checked in at ${result.timestamp}`;
  }
  if (result.status === "already_checked_in") {
    return `Already checked in at ${result.timestamp}`;
  }
  return result.message || "Invalid or unknown student";
}

export default function ScannerPage() {
  const [eventId, setEventId] = useState("orientation-2026");
  const [deviceId] = useState(() => crypto.randomUUID());
  const [isScanning, setIsScanning] = useState(false);
  const [feedback, setFeedback] = useState<string>("No scan yet");
  const [feedbackType, setFeedbackType] = useState<"ok" | "warn" | "error">("ok");
  const [lastScans, setLastScans] = useState<LocalScan[]>([]);

  const videoRef = useRef<HTMLVideoElement | null>(null);
  const readerRef = useRef<BrowserMultiFormatReader | null>(null);
  const controlsRef = useRef<IScannerControls | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const lastProcessedRef = useRef<{ value: string; time: number } | null>(null);

  const statusClass = useMemo(() => {
    if (feedbackType === "ok") return "feedback ok";
    if (feedbackType === "warn") return "feedback warn";
    return "feedback error";
  }, [feedbackType]);

  useEffect(() => {
    return () => {
      stopCamera();
    };
  }, []);

  async function refreshLastScans(targetEventId: string): Promise<void> {
    if (!targetEventId.trim()) return;
    try {
      const data = await getLastScans(targetEventId, 10);
      setLastScans(
        data.scans.map((scan) => ({
          studentId: scan.student_id,
          status: scan.status,
          timestamp: scan.timestamp
        }))
      );
    } catch {
      // Keep local list if API call fails.
    }
  }

  async function handleDecodedText(decoded: string): Promise<void> {
    const trimmed = decoded.trim();
    if (!trimmed || !eventId.trim()) return;

    const now = Date.now();
    if (
      lastProcessedRef.current &&
      lastProcessedRef.current.value === trimmed &&
      now - lastProcessedRef.current.time < 1500
    ) {
      return;
    }
    lastProcessedRef.current = { value: trimmed, time: now };

    try {
      const result = await postCheckin({
        event_id: eventId.trim(),
        student_id: trimmed,
        device_id: deviceId
      });

      if (result.status === "checked_in") {
        setFeedbackType("ok");
        setFeedback(`✅ ${statusText(result)}`);
      } else if (result.status === "already_checked_in") {
        setFeedbackType("warn");
        setFeedback(`⚠️ ${statusText(result)}`);
      } else {
        setFeedbackType("error");
        setFeedback(`❌ ${statusText(result)}`);
      }
      await refreshLastScans(eventId.trim());
    } catch (error: any) {
      const msg = error?.response?.data?.detail || "Check-in request failed";
      setFeedbackType("error");
      setFeedback(`❌ ${msg}`);
    }
  }

  async function startCamera(): Promise<void> {
    if (!eventId.trim()) {
      setFeedbackType("error");
      setFeedback("❌ Please enter event_id");
      return;
    }
    if (isScanning) return;

    try {
      const tempStream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: "environment" } }
      });
      tempStream.getTracks().forEach((track) => track.stop());

      readerRef.current = new BrowserMultiFormatReader();
      controlsRef.current = await readerRef.current.decodeFromVideoDevice(
        undefined,
        videoRef.current!,
        (result, error) => {
          if (result) {
            void handleDecodedText(result.getText());
          }
          if (error && error.name !== "NotFoundException") {
            setFeedbackType("error");
            setFeedback(`❌ Scanner error: ${error.message}`);
          }
        }
      );
      streamRef.current = videoRef.current?.srcObject as MediaStream | null;
      setIsScanning(true);
      setFeedbackType("ok");
      setFeedback("Camera started. Point barcode/QR at camera.");
      await refreshLastScans(eventId.trim());
    } catch (error: any) {
      setFeedbackType("error");
      setFeedback(`❌ Unable to access camera: ${error?.message || "unknown error"}`);
    }
  }

  function stopCamera(): void {
    controlsRef.current?.stop();
    controlsRef.current = null;
    readerRef.current?.reset();
    readerRef.current = null;
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
    setIsScanning(false);
  }

  return (
    <section className="card">
      <h2>Scanner</h2>
      <label htmlFor="eventId">Event ID</label>
      <input
        id="eventId"
        value={eventId}
        onChange={(e) => setEventId(e.target.value)}
        placeholder="e.g. orientation-2026"
      />

      <div className="buttons">
        <button onClick={() => void startCamera()} disabled={isScanning}>
          Start camera
        </button>
        <button onClick={stopCamera} disabled={!isScanning}>
          Stop camera
        </button>
      </div>

      <div className="video-wrap">
        <video ref={videoRef} muted playsInline className="video" />
      </div>
      <p className={statusClass}>{feedback}</p>

      <h3>Last 10 scans</h3>
      {lastScans.length === 0 ? (
        <p className="muted">No scans yet</p>
      ) : (
        <ul className="scan-list">
          {lastScans.map((scan, idx) => (
            <li key={`${scan.studentId}-${scan.timestamp}-${idx}`}>
              <strong>{scan.studentId}</strong> - {scan.status} - {scan.timestamp}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
