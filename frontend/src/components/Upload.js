import React, { useState, useEffect } from "react";
import axios from "axios";
import Player from "./Player";

export default function Upload() {
  const [file, setFile] = useState(null);
  const [trackId, setTrackId] = useState(null);
  const [mood, setMood] = useState("");
  const [detectedMood, setDetectedMood] = useState("");
  const [taskId, setTaskId] = useState(null);
  const [status, setStatus] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [stems, setStems] = useState([]);
  const [isUploading, setIsUploading] = useState(false);

  const moods = ["chill", "energetic", "lofi", "cinematic", "neutral"];

  const upload = async () => {
    if (!file) return;
    setIsUploading(true);
    setUploadProgress(0);
    const fd = new FormData();
    fd.append("file", file);
    try {
      const res = await axios.post("http://localhost:8000/upload", fd, {
        headers: { "Content-Type": "multipart/form-data" },
        onUploadProgress: (ev) => {
          if (ev.total) setUploadProgress(Math.round((ev.loaded * 100) / ev.total));
        },
      });
      setTrackId(res.data.track_id);
      setDetectedMood(res.data.mood);
      setMood(res.data.mood || "");
      // preview generator (preview.wav is saved)
      setPreviewUrl(`http://localhost:8000/storage/${res.data.track_id}/preview.wav`);
      // fetch stems list (may be empty if not ready yet)
      try {
        const s = await axios.get(`http://localhost:8000/track/${res.data.track_id}/stems`);
        setStems(s.data.stems || []);
      } catch (e) {
        // stems may not be ready yet; ignore
        setStems([]);
      }
    } catch (e) {
      console.error("Upload failed", e);
      alert("Upload failed: " + (e?.response?.data || e.message));
    } finally {
      setIsUploading(false);
    }
  };

  const startRemix = async () => {
    if (!trackId || !mood) return;
    try {
      const res = await axios.post(`http://localhost:8000/remix/${trackId}`, { target_mood: mood });
      setTaskId(res.data.task_id);
      setStatus("queued");
    } catch (e) {
      console.error("Remix request failed", e);
      alert("Remix request failed: " + (e?.response?.data || e.message));
    }
  };

  useEffect(() => {
    let iv;
    if (taskId) {
      iv = setInterval(async () => {
        try {
          const s = await axios.get(`http://localhost:8000/remix/status/${taskId}`);
          setStatus(s.data.status);
          if (s.data.status === "done") {
            clearInterval(iv);
            const res = await axios.get(`http://localhost:8000/remix/result/${taskId}`, { responseType: 'blob' });
            const url = URL.createObjectURL(res.data);
            setPreviewUrl(url);
          }
        } catch (e) {
          console.warn("Polling error", e);
        }
      }, 2000);
    }
    return () => clearInterval(iv);
  }, [taskId]);

  return (
    <div>
      <div>
        <input disabled={isUploading} type="file" accept="audio/*" onChange={(e) => setFile(e.target.files[0])} />
        <button disabled={isUploading} onClick={upload}>{isUploading ? `Uploading ${uploadProgress}%` : "Upload"}</button>
      </div>
      {uploadProgress > 0 && uploadProgress < 100 && (
        <div style={{ marginTop: 6 }}>Progress: {uploadProgress}%</div>
      )}
      {trackId && (
        <div style={{ marginTop: 12 }}>
          <div>Detected mood: <b>{detectedMood}</b></div>
          <label>Target mood:</label>
          <select value={mood} onChange={(e) => setMood(e.target.value)}>
            <option value="">--select--</option>
            {moods.map((m) => <option key={m} value={m}>{m}</option>)}
          </select>
          <button onClick={startRemix} disabled={!mood}>Make Remix</button>
        </div>
      )}
      {status && <div style={{ marginTop: 12 }}>Remix status: {status}</div>}
      {previewUrl && (
        <div style={{ marginTop: 12 }}>
          <Player src={previewUrl} label={status === 'done' ? 'Remix result' : 'Preview'} />
        </div>
      )}

      {stems && stems.length > 0 && (
        <div style={{ marginTop: 12 }}>
          <h4>Stems</h4>
          <ul>
            {stems.map((s) => (
              <li key={s} style={{ marginBottom: 8 }}>
                <span style={{ marginRight: 8 }}>{s}</span>
                <button onClick={() => setPreviewUrl(`http://localhost:8000/storage/${trackId}/${s}`)}>Play</button>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}