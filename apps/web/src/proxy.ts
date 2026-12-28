import { NextResponse, type NextRequest } from "next/server";

/**
 * Tells the backend that a request comes from our website, and from which internet address.
 * On your own computer there is no secret, and the backend then ignores both.
 */
export function proxy(request: NextRequest) {
  const headers = new Headers(request.headers);
  headers.delete("x-vidyora-proxy");
  headers.delete("x-vidyora-visitor");
  const secret = process.env.PROXY_SECRET;
  if (secret) {
    headers.set("x-vidyora-proxy", secret);
    // Vercel writes this header itself, so a visitor cannot fake it. Another host may not.
    const address = headers.get("x-forwarded-for")?.split(",")[0].trim();
    if (address) headers.set("x-vidyora-visitor", address);
  }
  return NextResponse.next({ request: { headers } });
}

export const config = { matcher: "/api/:path*" };
