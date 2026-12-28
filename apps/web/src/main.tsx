import React from 'react';
import ReactDOM from 'react-dom/client';
import { Capacitor } from '@capacitor/core';
import { StatusBar, Style } from '@capacitor/status-bar';
import App from './App';
import './index.css';

// Android native code applies system-bar and display-cutout insets to the
// WebView container. Mark the native surface so CSS does not apply those insets
// a second time. Mobile browsers continue to use CSS safe-area environment vars.
if (Capacitor.isNativePlatform()) {
  document.documentElement.classList.add('capacitor-native');
  void StatusBar.setStyle({ style: Style.Light });
  void StatusBar.setBackgroundColor({ color: '#101112' }).catch(() => undefined);
}

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);