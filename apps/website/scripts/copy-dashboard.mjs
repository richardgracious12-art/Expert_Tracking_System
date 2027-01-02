import { cpSync, existsSync, mkdirSync, rmSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
const here = dirname(fileURLToPath(import.meta.url));
const dashboardDist = resolve(here, "../../web/dist");
const destination = resolve(here, "../public/app");
if (!existsSync(resolve(dashboardDist, "index.html"))) {
  console.error("Dashboard build not found. Run the apps/web build first.");
  process.exit(1);
}
rmSync(destination, { recursive: true, force: true });
mkdirSync(destination, { recursive: true });
cpSync(dashboardDist, destination, { recursive: true });
console.log("SmartSpend dashboard copied into apps/website/public/app");
