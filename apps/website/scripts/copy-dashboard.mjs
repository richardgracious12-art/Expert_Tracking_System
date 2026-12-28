import { cpSync, copyFileSync, existsSync, mkdirSync, rmSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const dashboardDist = resolve(here, "../../web/dist");
const destination = resolve(here, "../public/app");
const dashboardServiceWorker = resolve(here, "../../web/public/sw.js");
const websiteServiceWorker = resolve(here, "../public/sw.js");

if (!existsSync(resolve(dashboardDist, "index.html"))) {
  console.error("Dashboard build not found. Run the apps/web build first.");
  process.exit(1);
}
if (!existsSync(dashboardServiceWorker)) {
  console.error("Dashboard service worker not found. Browser push cannot be packaged.");
  process.exit(1);
}

rmSync(destination, { recursive: true, force: true });
mkdirSync(destination, { recursive: true });
cpSync(dashboardDist, destination, { recursive: true });

// The dashboard runs at /app/ inside the public website, but it registers
// /sw.js with root scope. Publish the same worker at the website origin root.
copyFileSync(dashboardServiceWorker, websiteServiceWorker);
console.log("SmartSpend dashboard and root-scoped push service worker copied into apps/website/public");
