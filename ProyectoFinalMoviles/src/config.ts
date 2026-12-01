/**
 * FILE: src/config.ts  |  Address of the Django API (API_URL), used by src/api/client.ts.
 */
import Constants from 'expo-constants';
import { Platform } from 'react-native';

/**
 * Base address of the Django API.
 *
 * It is detected automatically so the same code works everywhere:
 * - Browser: the same machine that serves the page (localhost -> http://localhost:8000/api).
 * - Phone with Expo Go: Expo Go downloads the app from the PC (for example 192.168.1.50:8081),
 *   so the API is on that same PC, port 8000 -> http://192.168.1.50:8000/api.
 * - Android emulator without that information: 10.0.2.2 is the PC seen from the emulator.
 *
 * On the phone a .env with a local IP (192.168...) is ignored on purpose: the IP is detected every time.
 * To point the app to an API on the internet, create a .env file with: EXPO_PUBLIC_API_URL=https://my-api.com/api
 * (restart "npx expo start -c" after changing it).
 *
 * Remember: for the phone to reach the API, Django must run with
 *   python manage.py runserver 0.0.0.0:8000      (or .\start_api.ps1 in the CamaronCrudo folder)
 * and the phone must be on the same Wi-Fi as the PC.
 */
const API_PORT = 8000;

/** Host of the PC that runs Metro, taken from the different places Expo stores it. */
function devServerHost(): string | null {
  const constants = Constants as unknown as {
    expoConfig?: { hostUri?: string } | null;
    expoGoConfig?: { debuggerHost?: string } | null;
    manifest2?: { extra?: { expoGo?: { debuggerHost?: string } } } | null;
  };
  const hostUri =
    constants.expoConfig?.hostUri ??
    constants.expoGoConfig?.debuggerHost ??
    constants.manifest2?.extra?.expoGo?.debuggerHost;
  if (!hostUri) return null;
  const host = hostUri.split(':')[0];
  // With "expo start --tunnel" the host is an exp.direct address that does not have the API
  if (!host || host.endsWith('.exp.direct')) return null;
  return host;
}

/** True for addresses that only exist inside a home or school network (192.168.x.x, 10.x.x.x, 172.16-31.x.x). */
function isLocalNetworkHost(host: string): boolean {
  return /^(192\.168\.|10\.|172\.(1[6-9]|2\d|3[01])\.)/.test(host) || host === 'localhost' || host === '127.0.0.1';
}

/** "http://192.168.1.70:8000/api" -> "192.168.1.70" */
function hostOf(url: string): string {
  return url.replace(/^[a-z]+:\/\//i, '').split(/[/:]/)[0];
}

/** Chooses the API address depending on where the app runs (browser, phone with Expo Go, emulator). */
function detectApiUrl(): string {
  const fromEnv = process.env.EXPO_PUBLIC_API_URL?.replace(/\/+$/, '');

  if (Platform.OS === 'web') {
    if (fromEnv && !isLocalNetworkHost(hostOf(fromEnv))) return fromEnv;
    const host = typeof window !== 'undefined' && window.location?.hostname ? window.location.hostname : '127.0.0.1';
    return `http://${host}:${API_PORT}/api`;
  }

  // Phone with Expo Go: the PC that serves the app is the one that runs the API.
  // Its IP changes when the Wi-Fi changes, so it is taken from Expo every time. A .env that points to a
  // local-network IP is ignored here, because it is usually an old IP from another network
  // (that made the login fail with "No se pudo conectar"). A .env with a real domain is still respected.
  const host = devServerHost();
  if (fromEnv) {
    if (!host || !isLocalNetworkHost(hostOf(fromEnv))) return fromEnv;
  }
  if (host) return `http://${host}:${API_PORT}/api`;

  return Platform.OS === 'android' ? `http://10.0.2.2:${API_PORT}/api` : `http://127.0.0.1:${API_PORT}/api`;
}

export const API_URL = detectApiUrl();
