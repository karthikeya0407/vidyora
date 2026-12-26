import "server-only";

import { readPrivate } from "./backend";

export type CurrentUser = { id: string; display_name: string; email: string; role: string };

export const getCurrentUser = () => readPrivate<CurrentUser>("/auth/me");
