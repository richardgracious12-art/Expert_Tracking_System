// During local development, open the live apps/web Vite server directly.
// In production, use the dashboard bundle packaged at /app/ on this website.
const isLocalDevelopment = ["localhost", "127.0.0.1"].includes(window.location.hostname);
window.SMARTSPEND_CONFIG = {
  dashboardUrl: isLocalDevelopment ? "http://localhost:5173/" : "/app/index.html",
  embedDashboard: true
};
