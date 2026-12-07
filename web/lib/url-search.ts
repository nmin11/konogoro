import { useSyncExternalStore } from "react";

// The query string as a store.
// useSearchParams would keep the list out of the prerendered page (static export),
// so the page is built for an empty query and the browser takes over from there.

const CHANGED = "konogoro:search";

function subscribe(onChange: () => void): () => void {
  window.addEventListener("popstate", onChange);
  window.addEventListener(CHANGED, onChange);
  return () => {
    window.removeEventListener("popstate", onChange);
    window.removeEventListener(CHANGED, onChange);
  };
}

/** The current query string, "" while prerendering. */
export function useUrlSearch(): string {
  return useSyncExternalStore(
    subscribe,
    () => window.location.search,
    () => "",
  );
}

/** push adds a history entry (a page turn); replace does not (a filter change). */
export function setUrlSearch(search: string, mode: "push" | "replace"): void {
  const url = window.location.pathname + search;
  if (mode === "push") window.history.pushState(null, "", url);
  else window.history.replaceState(null, "", url);
  window.dispatchEvent(new Event(CHANGED));
}
