import { useEffect, useState } from 'react';
import { onBusyChange } from '../api.js';

// "You're in line" notice. Shows while any request is waiting for the server to
// have room (see the waiting room in api.js and server/services/busy.py). The
// request goes through on its own once there's room, so there's nothing to click.
export default function WaitingRoom() {
  const [busy, setBusy] = useState(false);
  const [shown, setShown] = useState(false);

  useEffect(() => onBusyChange(setBusy), []);

  // Wait a moment before showing it, so a short wait doesn't flash a notice.
  useEffect(() => {
    if (!busy) { setShown(false); return; }
    const t = setTimeout(() => setShown(true), 800);
    return () => clearTimeout(t);
  }, [busy]);

  // The live region is always in the page, so screen readers announce it when it fills in.
  return (
    <div role="status" aria-live="polite" style={{ position:"fixed", left:0, right:0, bottom:20, zIndex:1000,
      display:"flex", justifyContent:"center", pointerEvents:"none", padding:"0 14px" }}>
      {shown && (
        <div style={{ pointerEvents:"auto", maxWidth:560, display:"flex", gap:12, alignItems:"center",
          padding:"12px 16px", background:"var(--amber-wash)", border:"2px solid var(--amber)", borderRadius:12,
          color:"var(--ink)", fontSize:14.5, fontWeight:600, boxShadow:"0 6px 20px rgba(0,0,0,.15)" }}>
          <style>{"@keyframes cr-wait-spin{to{transform:rotate(360deg)}}"}</style>
          <span aria-hidden="true" style={{ flex:"none", width:18, height:18, borderRadius:"50%",
            border:"3px solid var(--amber)", borderTopColor:"transparent", animation:"cr-wait-spin 1s linear infinite" }} />
          <span>
            <strong>You're in line.</strong> Lots of people are using CampusReserve right now.
            Your request will go through on its own as soon as there's room, so there's no need to refresh or click again.
          </span>
        </div>
      )}
    </div>
  );
}
