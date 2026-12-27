// Where the Django backend lives.
// On your own computer it is the local server; on the live site it is the
// Vercel backend (project "jgm-backend"). If its address changes, change API_URL
// and the connect-src address in render.yaml's Content-Security-Policy.
(function () {
    const API_URL = "https://jgm-backend.vercel.app";
    const LOCAL_API_URL = "http://127.0.0.1:8000";

    const host = window.location.hostname;
    const isLocal = host === "localhost" || host === "127.0.0.1" || host === "";

    // A live stream to show on the homepage straight away (special events).
    // Paste the YouTube link and when to stop showing it (India time).
    // The website also finds live streams by itself; this is a manual pin.
    const LIVE_NOW = {
        url: "https://www.youtube.com/live/lb_tGWLbH8w",
        title: "Grand Christmas Celebration",
        until: "2026-12-21T00:00:00+05:30"
    };

    // Backup live status, written every 5 minutes by GitHub Actions
    // (.github/workflows/live-status.yml). Used when the backend is down.
    const LIVE_STATUS_URL = "https://raw.githubusercontent.com/bejr1833/jgm-website/live-status/live.json";

    window.JGM_CONFIG = Object.freeze({
        API_BASE_URL: isLocal ? LOCAL_API_URL : API_URL,
        LIVE_STATUS_URL: LIVE_STATUS_URL,
        LIVE_NOW: LIVE_NOW
    });
})();
