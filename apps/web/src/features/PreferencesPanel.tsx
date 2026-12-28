import { ChangeEvent, useEffect, useState } from "react";
import { Bell, Camera, Check, Palette, ShieldCheck, UserRound, X, Smartphone } from "lucide-react";
import { getToken, supabase, User, uploadProfileAvatar } from "../api/client";

const API = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "");
type AlertPrefs = Record<string, boolean>;
type PushConfig = { configured: boolean; public_key?: string | null; reason?: string };
type Props = { user: User; onClose: () => void; onProfileUpdated: (user: User) => void };
const avatarKey = (id: string) => `smartspend_profile_avatar_${id}`;

function decodeVapidKey(value: string): Uint8Array {
  const padding = "=".repeat((4 - value.length % 4) % 4);
  const base64 = (value + padding).replace(/-/g, "+").replace(/_/g, "/");
  const raw = window.atob(base64);
  return Uint8Array.from(raw, (char) => char.charCodeAt(0));
}

async function authenticatedFetch(path: string, init: RequestInit = {}) {
  const response = await fetch(API + path, {
    ...init,
    headers: {
      Authorization: "Bearer " + getToken(),
      ...(init.body ? { "Content-Type": "application/json" } : {}),
      ...init.headers,
    },
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || "The request could not be completed.");
  return data;
}

export default function PreferencesPanel({ user, onClose, onProfileUpdated }: Props) {
  const [name, setName] = useState(user.full_name || "");
  const [avatar, setAvatar] = useState(() => user.avatar_url || localStorage.getItem(avatarKey(user.id)) || "");
  const [theme, setTheme] = useState(() => localStorage.getItem("smartspend_theme") || "dark");
  const [compact, setCompact] = useState(() => localStorage.getItem("smartspend_compact") === "true");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [alertPrefs, setAlertPrefs] = useState<AlertPrefs>({});
  const [alertsLoading, setAlertsLoading] = useState(true);
  const [alertsSaving, setAlertsSaving] = useState(false);
  const [alertsMessage, setAlertsMessage] = useState("");
  const [alertsError, setAlertsError] = useState("");
  const [pushBusy, setPushBusy] = useState(false);
  const [pushReady, setPushReady] = useState(false);

  useEffect(() => {
    if (!supabase || user.avatar_url || !avatar.startsWith("data:image/")) return;
    let active = true;
    (async () => {
      try {
        const blob = await (await fetch(avatar)).blob();
        const extension = blob.type === "image/png" ? "png" : blob.type === "image/webp" ? "webp" : "jpg";
        const file = new File([blob], `profile.${extension}`, { type: blob.type || "image/jpeg" });
        if (file.size > 2 * 1024 * 1024) return;
        const avatarUrl = await uploadProfileAvatar(file);
        const { error: updateError } = await supabase!.auth.updateUser({ data: { avatar_url: avatarUrl } });
        if (updateError) throw updateError;
        if (active) {
          localStorage.removeItem(avatarKey(user.id));
          setAvatar(avatarUrl);
          onProfileUpdated({ ...user, avatar_url: avatarUrl });
          setMessage("Your previous device photo has been moved to secure account storage.");
        }
      } catch (cause) {
        if (active) setError(cause instanceof Error ? `Could not migrate your existing photo: ${cause.message}` : "Could not migrate your existing photo.");
      }
    })();
    return () => { active = false; };
  }, [user.id, user.avatar_url]);

  useEffect(() => {
    document.body.dataset.theme = theme;
    document.documentElement.style.colorScheme = theme === "system" ? "light dark" : "dark";
    return () => { delete document.body.dataset.theme; document.documentElement.style.colorScheme = ""; };
  }, [theme]);
  useEffect(() => {
    document.body.classList.toggle("smartspend-compact", compact);
    return () => document.body.classList.remove("smartspend-compact");
  }, [compact]);

  useEffect(() => {
    let active = true;
    // Load preferences and API push capability independently. A preferences
    // request failure must not falsely report that VAPID setup is missing.
    authenticatedFetch("/advanced/notifications/push-config")
      .then((config: PushConfig) => { if (active) setPushReady(!!config.configured && !!config.public_key); })
      .catch((cause: unknown) => {
        if (active) setAlertsError(cause instanceof Error ? "Could not check browser push setup: " + cause.message : "Could not check browser push setup.");
      });
    authenticatedFetch("/advanced/notification-preferences")
      .then((prefs: AlertPrefs) => { if (active) setAlertPrefs(prefs || {}); })
      .catch((cause: unknown) => {
        if (active) setAlertsError(cause instanceof Error ? "Could not load alert preferences: " + cause.message : "Could not load alert preferences.");
      })
      .finally(() => { if (active) setAlertsLoading(false); });
    return () => { active = false; };
  }, []);

  const enableBrowserPush = async () => {
    if (!("serviceWorker" in navigator) || !("PushManager" in window) || !("Notification" in window)) {
      throw new Error("This browser does not support web push notifications.");
    }
    if (!window.isSecureContext) throw new Error("Push notifications require HTTPS (localhost is allowed for development).");
    const config = await authenticatedFetch("/advanced/notifications/push-config") as PushConfig;
    if (!config.configured || !config.public_key) {
      throw new Error(config.reason || "Browser push is not configured on the API yet.");
    }
    const permission = Notification.permission === "granted" ? "granted" : await Notification.requestPermission();
    if (permission !== "granted") throw new Error("Notification permission was not granted in your browser.");
    const applicationServerKey = decodeVapidKey(config.public_key);
    if (applicationServerKey.length !== 65 || applicationServerKey[0] !== 4) {
      throw new Error("The API returned an invalid VAPID public key. Check the server configuration.");
    }
    const registration = await navigator.serviceWorker.register("/sw.js", { scope: "/" });
    await registration.update();
    await navigator.serviceWorker.ready;
    let subscription = await registration.pushManager.getSubscription();
    if (subscription) {
      const existingKey = subscription.options.applicationServerKey;
      const existingBytes = existingKey ? new Uint8Array(existingKey) : null;
      const sameKey = !!existingBytes && existingBytes.length === applicationServerKey.length
        && existingBytes.every((value, index) => value === applicationServerKey[index]);
      if (!sameKey) {
        await subscription.unsubscribe();
        subscription = null;
      }
    }
    if (!subscription) {
      try {
        subscription = await registration.pushManager.subscribe({
          userVisibleOnly: true,
          applicationServerKey: applicationServerKey as BufferSource,
        });
      } catch (cause) {
        const detail = cause instanceof Error ? cause.message : "Unknown browser push-service error.";
        throw new Error("Your browser could not create a push subscription. Check that the browser's push service is reachable, then try again. Details: " + detail);
      }
    }
    await authenticatedFetch("/advanced/notifications/push-subscriptions", {
      method: "POST",
      body: JSON.stringify({ subscription: subscription.toJSON(), user_agent: navigator.userAgent }),
    });
    setPushReady(true);
  };

  const disableBrowserPush = async () => {
    if ("serviceWorker" in navigator) {
      const registration = await navigator.serviceWorker.getRegistration("/");
      const subscription = await registration?.pushManager.getSubscription();
      if (subscription) {
        await authenticatedFetch("/advanced/notifications/push-subscriptions", {
          method: "DELETE",
          body: JSON.stringify({ endpoint: subscription.endpoint }),
        });
        await subscription.unsubscribe();
      }
    }
  };

  const changePushSetting = async (enabled: boolean) => {
    setPushBusy(true); setAlertsError(""); setAlertsMessage("");
    try {
      if (enabled) await enableBrowserPush();
      else await disableBrowserPush();
      const updatedPrefs = { ...alertPrefs, push_enabled: enabled };
      await authenticatedFetch("/advanced/notification-preferences", { method: "PUT", body: JSON.stringify(updatedPrefs) });
      setAlertPrefs(updatedPrefs);
      setAlertsMessage(enabled ? "Push notifications are enabled for this browser." : "Push notifications disabled for this browser.");
    } catch (cause) {
      setAlertsError(cause instanceof Error ? cause.message : "Could not update push notifications.");
    } finally { setPushBusy(false); }
  };

  const saveAlerts = async () => {
    setAlertsSaving(true); setAlertsError(""); setAlertsMessage("");
    try {
      await authenticatedFetch("/advanced/notification-preferences", {
        method: "PUT",
        body: JSON.stringify(alertPrefs),
      });
      setAlertsMessage("Smart alert settings saved.");
    } catch (cause) {
      setAlertsError(cause instanceof Error ? cause.message : "Could not save alert settings.");
    } finally { setAlertsSaving(false); }
  };

  const sendTestPush = async () => {
    setPushBusy(true); setAlertsError(""); setAlertsMessage("");
    try {
      const result = await authenticatedFetch("/advanced/notifications/push-test", { method: "POST" });
      setAlertsMessage(result.message || "Test notification sent.");
    } catch (cause) {
      setAlertsError(cause instanceof Error ? cause.message : "Could not send a test notification.");
    } finally { setPushBusy(false); }
  };

  const chooseAvatar = async (event: ChangeEvent<HTMLInputElement>) => {
    const input = event.currentTarget;
    const file = input.files?.[0];
    if (!file) return;
    setBusy(true); setError(""); setMessage("");
    try {
      if (!file.type.startsWith("image/")) throw new Error("Choose an image file.");
      if (file.size > 2 * 1024 * 1024) throw new Error("Profile images must be 2 MB or smaller.");
      if (!supabase) throw new Error("Supabase authentication is not configured.");
      const avatarUrl = await uploadProfileAvatar(file);
      const { error: updateError } = await supabase.auth.updateUser({ data: { avatar_url: avatarUrl } });
      if (updateError) throw updateError;
      localStorage.removeItem(avatarKey(user.id));
      setAvatar(avatarUrl);
      onProfileUpdated({ ...user, avatar_url: avatarUrl });
      setMessage("Profile photo uploaded and saved to your account.");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not upload profile photo.");
    } finally { setBusy(false); input.value = ""; }
  };

  const saveProfile = async () => {
    setBusy(true); setError(""); setMessage("");
    try {
      if (!supabase) throw new Error("Profile name updates require Supabase authentication.");
      const { error: updateError } = await supabase.auth.updateUser({ data: { full_name: name.trim() } });
      if (updateError) throw updateError;
      onProfileUpdated({ ...user, full_name: name.trim() || null });
      setMessage("Profile details updated.");
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Could not update profile."); }
    finally { setBusy(false); }
  };

  const initials = (name || user.email).trim().slice(0, 1).toUpperCase();
  const alertOptions = [
    ["budget_warnings", "Budget threshold warnings", "Know when a category is approaching its limit."],
    ["recurring_reminders", "Recurring payment reminders", "Get a heads-up before scheduled payments."],
    ["goal_milestones", "Savings goal milestones", "Celebrate progress towards your targets."],
    ["anomaly_alerts", "Unusual activity alerts", "Review spending that differs from your normal pattern."],
    ["email_enabled", "Email notifications", "Allow eligible alerts to be delivered by email."],
  ];

  return <div className="preferences-overlay" role="presentation" onMouseDown={e => { if (e.target === e.currentTarget) onClose(); }}>
    <section className="preferences-dialog" role="dialog" aria-modal="true" aria-labelledby="preferences-title">
      <header className="preferences-header"><div><span className="eyebrow">ACCOUNT & DISPLAY</span><h2 id="preferences-title">Preferences</h2><p>Make SmartSpend feel like your own workspace.</p></div><button className="icon-btn" onClick={onClose} aria-label="Close preferences"><X size={20}/></button></header>
      <div className="preferences-body">
        <section className="preferences-section">
          <div className="preferences-section-title"><UserRound size={18}/><div><b>Profile identity</b><small>Your account details and profile image</small></div></div>
          <div className="profile-editor"><div className="profile-photo">{avatar ? <img src={avatar} alt="Profile"/> : <span>{initials}</span>}<label className="photo-edit" title="Choose profile photo"><Camera size={15}/><input type="file" accept="image/*" onChange={chooseAvatar} aria-label="Choose profile photo"/></label></div><div><b>{name || "Your profile"}</b><small>{user.email}</small><p>JPG, PNG, WebP or GIF · maximum 2 MB</p></div></div>
          <label className="preferences-field">Display name<input value={name} onChange={e => setName(e.target.value)} maxLength={80} placeholder="Your name"/></label>
          <button className="primary-btn" onClick={saveProfile} disabled={busy}>{busy ? "Saving…" : "Save profile"}</button>
        </section>
        <section className="preferences-section">
          <div className="preferences-section-title"><Palette size={18}/><div><b>Appearance</b><small>Personalise your dashboard display</small></div></div>
          <label className="preferences-field">Colour theme<select value={theme} onChange={e => { setTheme(e.target.value); localStorage.setItem("smartspend_theme", e.target.value); }}><option value="dark">Midnight dark</option><option value="system">System default</option></select></label>
          <label className="preferences-toggle"><span><b>Compact workspace</b><small>Reduce spacing to fit more information on screen.</small></span><input type="checkbox" checked={compact} onChange={e => { setCompact(e.target.checked); localStorage.setItem("smartspend_compact", String(e.target.checked)); document.body.classList.toggle("smartspend-compact", e.target.checked); }}/></label>
        </section>
        <section className="preferences-section">
          <div className="preferences-section-title"><Bell size={18}/><div><b>Smart alerts</b><small>Choose which reminders and notifications matter to you.</small></div></div>
          {alertsLoading ? <p className="muted" role="status">Loading alert settings…</p> : <>
            <div className="preference-list">
              {alertOptions.map(([key, label, desc]) => <label className="preference-row" key={key}><span><b>{label}</b><small>{desc}</small></span><input type="checkbox" checked={!!alertPrefs[key]} onChange={e => { setAlertPrefs({ ...alertPrefs, [key]: e.target.checked }); setAlertsMessage(""); }}/></label>)}
              <label className="preference-row"><span><b>Push notifications</b><small>Receive alerts on this browser, even when SmartSpend is not open.</small></span><input type="checkbox" checked={!!alertPrefs.push_enabled} disabled={pushBusy || !pushReady} onChange={e => void changePushSetting(e.target.checked)}/></label>
            </div>
            {!pushReady && <div className="advanced-note"><b>Browser push setup required</b><p>Browser push is unavailable until the API reports a valid VAPID configuration and the subscription service is ready.</p></div>}
            {pushReady && !!alertPrefs.push_enabled && <div className="push-test-row"><span><Smartphone size={17}/> This browser is registered for push.</span><button className="secondary-btn" onClick={sendTestPush} disabled={pushBusy}>{pushBusy ? "Sending…" : "Send test notification"}</button></div>}
          </>}
          <div className="advanced-actions"><button className="primary-btn" onClick={saveAlerts} disabled={alertsLoading || alertsSaving}>{alertsSaving ? "Saving…" : "Save alert settings"}</button>{alertsMessage && <span className="save-confirmation" role="status">{alertsMessage}</span>}</div>
          {alertsError && <div className="notice error" role="alert">{alertsError}</div>}
          <p className="advanced-footnote">Browser push requires HTTPS (localhost is supported), browser permission, and API VAPID configuration. Email delivery requires server-side email configuration.</p>
        </section>
        <div className="preferences-privacy"><ShieldCheck size={18}/><span><b>Privacy note</b><small>Your profile photo is stored securely in your account’s Supabase Storage and syncs across your signed-in devices.</small></span></div>
        {message && <div className="preferences-success"><Check size={16}/>{message}</div>}{error && <div className="notice error">{error}</div>}
      </div>
      <footer className="preferences-footer"><span>SmartSpend AI · Personal workspace</span><button className="secondary-btn" onClick={onClose}>Done</button></footer>
    </section>
  </div>;
}
