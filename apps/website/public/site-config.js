// Open the main apps/web dashboard directly.
// The website build copies the production apps/web bundle into /app/.
// Local development opens the live Vite dashboard on port 5173.
const isLocalDevelopment = ["localhost", "127.0.0.1"].includes(window.location.hostname);
window.SMARTSPEND_CONFIG = {
  dashboardUrl: isLocalDevelopment ? "http://localhost:5173/" : "/app/",
  // Navigate to the dashboard instead of loading it inside a landing-page iframe.
  embedDashboard: false,
  openNativeAppOnAndroid: true
};
