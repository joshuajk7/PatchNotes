// Minimal player stub — in future use wavesurfer.js to display waveform + spectrogram
import React, { useRef } from "react";

export default function Player({ src, label }) {
  const ref = useRef(null);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
      {label && <div style={{ fontSize: 12, color: "#444" }}>{label}</div>}
      <audio ref={ref} controls src={src} style={{ width: "100%" }} />
    </div>
  );
}