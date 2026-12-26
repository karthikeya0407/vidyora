"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

const USUAL_ZONE = "Asia/Kolkata"; // must match the backend's planner/router.py

/** Tells the backend which day it is for students outside India. In India nothing is stored. */
export function RememberZone() {
  const router = useRouter();
  useEffect(() => {
    const zone = Intl.DateTimeFormat().resolvedOptions().timeZone;
    const saved = document.cookie.split("; ").find((one) => one.startsWith("zone="));
    // Some browsers still use the old name.
    const usual = zone === USUAL_ZONE || zone === "Asia/Calcutta";
    const wanted = usual ? undefined : `zone=${encodeURIComponent(zone)}`;
    if (saved === wanted) return;
    document.cookie = `${wanted ?? "zone="}; path=/; samesite=lax; max-age=${wanted ? 31_536_000 : 0}`;
    router.refresh();
  }, [router]);
  return null;
}
