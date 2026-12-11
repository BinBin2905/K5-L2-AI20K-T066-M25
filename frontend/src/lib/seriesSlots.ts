export function sameSlots(a: string[], b: string[]) {
  return a.length === b.length && new Set(a).size === a.length && new Set(b).size === b.length
    && a.every((slot) => b.includes(slot));
}

