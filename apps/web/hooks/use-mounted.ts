import { useSyncExternalStore } from "react";

const subscribe = () => () => {};
const getSnapshot = () => true;
const getServerSnapshot = () => false;

/**
 * Trả về true sau hydration, false khi render trên server.
 * Thay cho pattern `useState(false)` + `useEffect(() => setMounted(true), [])`.
 */
export function useMounted(): boolean {
  return useSyncExternalStore(subscribe, getSnapshot, getServerSnapshot);
}
