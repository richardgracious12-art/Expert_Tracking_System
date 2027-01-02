import { useCallback, useEffect, useState } from "react";
import { App } from "@capacitor/app";
import { Browser } from "@capacitor/browser";
import { Capacitor } from "@capacitor/core";
import { CheckCircle2, Download, RefreshCw, Smartphone } from "lucide-react";

type UpdateManifest = {
  versionCode: number;
  versionName: string;
  title: string;
  description: string;
  releaseNotes: string[];
  apkUrl: string;
};

type CheckState = "checking" | "available" | "current" | "error" | "idle";

const MANIFEST_URL =
  "https://api.github.com/repos/richardgracious12-art/Expert_Tracking_System/contents/apps/mobile/update-manifest.json?ref=main";

function isValidManifest(value: unknown): value is UpdateManifest {
  if (!value || typeof value !== "object") return false;
  const item = value as Record<string, unknown>;
  let apkUrl: URL;
  try {
    apkUrl = new URL(String(item.apkUrl || ""));
  } catch {
    return false;
  }
  return (
    Number.isInteger(item.versionCode) &&
    Number(item.versionCode) > 0 &&
    typeof item.versionName === "string" &&
    typeof item.title === "string" &&
    typeof item.description === "string" &&
    Array.isArray(item.releaseNotes) &&
    item.releaseNotes.every((note) => typeof note === "string") &&
    apkUrl.protocol === "https:" &&
    apkUrl.hostname === "raw.githubusercontent.com"
  );
}

export default function AppUpdateSection() {
  const [state, setState] = useState<CheckState>("idle");
  const [manifest, setManifest] = useState<UpdateManifest | null>(null);
  const [currentVersion, setCurrentVersion] = useState("—");
  const [currentBuild, setCurrentBuild] = useState(0);
  const [error, setError] = useState("");

  const checkForUpdates = useCallback(async () => {
    setState("checking");
    setError("");
    try {
      const appInfo = await App.getInfo();
      const build = Number.parseInt(appInfo.build, 10);
      setCurrentVersion(appInfo.version);
      setCurrentBuild(Number.isFinite(build) ? build : 0);

      const response = await fetch(`${MANIFEST_URL}?check=${Date.now()}`, {
        cache: "no-store",
        headers: { Accept: "application/json" },
      });
      if (!response.ok) throw new Error(`Update server returned ${response.status}.`);
      const file = await response.json() as { content?: string; encoding?: string };
      if (file.encoding !== "base64" || typeof file.content !== "string") {
        throw new Error("The update information could not be decoded.");
      }
      const binary = atob(file.content.replace(/\s/g, ""));
      const bytes = Uint8Array.from(binary, (character) => character.charCodeAt(0));
      const candidate: unknown = JSON.parse(new TextDecoder().decode(bytes));
      if (!isValidManifest(candidate)) throw new Error("The update information is invalid.");

      setManifest(candidate);
      setState(candidate.versionCode > (Number.isFinite(build) ? build : 0) ? "available" : "current");
    } catch (cause) {
      setState("error");
      setError(cause instanceof Error ? cause.message : "Could not check for updates.");
    }
  }, []);

  useEffect(() => {
    if (Capacitor.isNativePlatform() && Capacitor.getPlatform() === "android") {
      void checkForUpdates();
    }
  }, [checkForUpdates]);

  if (!Capacitor.isNativePlatform() || Capacitor.getPlatform() !== "android") return null;

  const installUpdate = async () => {
    if (!manifest) return;
    try {
      await Browser.open({ url: manifest.apkUrl });
    } catch {
      setError("Could not open the APK download. Please try checking again.");
      setState("error");
    }
  };

  return (
    <section className="preferences-section app-update-section">
      <div className="preferences-section-title">
        <Smartphone size={18} />
        <div>
          <b>App updates</b>
          <small>Check for the latest SmartSpend Android version.</small>
        </div>
      </div>
      <div className="app-update-current">
        <span>Installed version</span>
        <strong>v{currentVersion}</strong>
      </div>
      {state === "checking" && (
        <p className="app-update-status" role="status"><RefreshCw size={15} className="app-update-spin" /> Checking for updates…</p>
      )}
      {state === "current" && (
        <p className="app-update-status success" role="status"><CheckCircle2 size={16} /> No new updates available. You&apos;re using the latest version.</p>
      )}
      {state === "available" && manifest && (
        <div className="app-update-release" role="status">
          <div className="app-update-badge">UPDATE AVAILABLE · v{manifest.versionName}</div>
          <h3>{manifest.title}</h3>
          <p>{manifest.description}</p>
          {manifest.releaseNotes.length > 0 && (
            <ul>{manifest.releaseNotes.map((note, index) => <li key={index}>{note}</li>)}</ul>
          )}
          <p className="app-update-install-note">The APK will download. Open the downloaded file and approve Android&apos;s installation prompt to finish updating.</p>
          <button className="primary-btn" onClick={installUpdate}><Download size={16} /> Update app</button>
        </div>
      )}
      {state === "error" && <p className="app-update-status error" role="alert">{error || "Could not check for updates."}</p>}
      <button className="secondary-btn app-update-check" onClick={() => void checkForUpdates()} disabled={state === "checking"}>
        <RefreshCw size={15} className={state === "checking" ? "app-update-spin" : ""} />
        {state === "checking" ? "Checking…" : "Check for updates"}
      </button>
      <small className="app-update-footnote">Current build: {currentBuild || "Unavailable"} · Updates are verified by Android using the app&apos;s signing certificate.</small>
    </section>
  );
}
