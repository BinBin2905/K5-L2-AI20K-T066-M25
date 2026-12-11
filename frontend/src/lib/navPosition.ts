export const positions = ["left", "right", "top", "bottom"] as const;
export type NavPosition = (typeof positions)[number];

