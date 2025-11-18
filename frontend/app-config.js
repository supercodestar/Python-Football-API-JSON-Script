// Global configuration for the ValueShots frontend.
// Update `apiBaseUrl` to point to your deployed backend when needed.
window.APP_CONFIG = window.APP_CONFIG || {};
window.APP_CONFIG.apiBaseUrl =
  window.APP_CONFIG.apiBaseUrl ||
  (function computeDefault() {
    try {
      const origin = window.location.origin;
      if (origin && origin !== 'null' && !origin.startsWith('file')) {
        return origin;
      }
    } catch (_err) {
      // ignore and fall back to localhost
    }
    return 'http://localhost:8000';
  })();

