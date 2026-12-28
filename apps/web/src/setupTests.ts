import '@testing-library/jest-dom';

// Node 26 exposes a native localStorage stub that is undefined without
// --localstorage-file. Provide a jsdom-compatible in-memory implementation
// so Supabase client.ts can call it safely at module initialisation time.
if (typeof localStorage === 'undefined' || localStorage === null) {
  const store: Record<string, string> = {};
  Object.defineProperty(globalThis, 'localStorage', {
    value: {
      getItem: (k: string) => store[k] ?? null,
      setItem: (k: string, v: string) => { store[k] = v; },
      removeItem: (k: string) => { delete store[k]; },
      clear: () => { Object.keys(store).forEach(k => delete store[k]); },
      get length() { return Object.keys(store).length; },
      key: (i: number) => Object.keys(store)[i] ?? null,
    },
    writable: true,
  });
}