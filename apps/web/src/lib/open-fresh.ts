/**
 * Opens a page with a full load. Used after logging in or out, so nothing belonging to the
 * previous person stays in the browser's memory. Ordinary links should use <Link> instead.
 */
export function openFresh(path: "/dashboard" | "/login" | "/account-deleted") {
  window.location.assign(path);
}
