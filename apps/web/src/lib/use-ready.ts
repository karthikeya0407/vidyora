import { useSyncExternalStore } from "react";

const never = () => () => {};

/**
 * False until the page can react. Switch off boxes and menus until then: on a slow phone, an early
 * tap would change what they show without saving it.
 */
export const useReady = () =>
  useSyncExternalStore(
    never,
    () => true,
    () => false,
  );
