import "server-only";

import { cookies } from "next/headers";
import { notFound, redirect } from "next/navigation";

const API_URL = process.env.API_INTERNAL_URL ?? "http://127.0.0.1:8100";

/** Reads something private for the person who is logged in. Everyone else goes to the login page. */
export async function readPrivate<T>(path: string): Promise<T> {
  const cookie = (await cookies()).toString();
  const headers = { cookie, "x-vidyora-proxy": process.env.PROXY_SECRET ?? "" };
  const response = await fetch(`${API_URL}${path}`, { headers, cache: "no-store" });
  if (response.status === 401) redirect("/login");
  if (response.status === 404) notFound();
  if (!response.ok) throw new Error(`The backend answered ${response.status}`);
  return response.json();
}
