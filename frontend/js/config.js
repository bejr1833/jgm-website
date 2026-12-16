// Where the Django backend lives.
// On your own computer it is the local server; on the live site it is the Render backend.
// If Render gives the service a different address, change RENDER_API_URL.
(function () {
    const RENDER_API_URL = "https://jgm-backend-4zss.onrender.com";
    const LOCAL_API_URL = "http://127.0.0.1:8000";

    const host = window.location.hostname;
    const isLocal = host === "localhost" || host === "127.0.0.1" || host === "";

    window.JGM_CONFIG = Object.freeze({
        API_BASE_URL: isLocal ? LOCAL_API_URL : RENDER_API_URL
    });
})();
