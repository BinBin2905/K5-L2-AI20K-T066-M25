// Health endpoints + query key.
import { http } from "./client";
import type { HealthResponse } from "./schema";

export const healthKeys = { root: ["health"] as const };
export const getHealth = () => http.get<HealthResponse>("/health");
