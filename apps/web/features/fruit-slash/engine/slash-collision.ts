export interface Point { x: number; y: number }
export interface SlashTarget extends Point { id: string; radius: number }

/** First circle entered along a finite slash, independent of target array order. */
export function firstSlashHit(from: Point, to: Point, targets: readonly SlashTarget[]): string | null {
  const dx = to.x - from.x;
  const dy = to.y - from.y;
  const lengthSquared = dx * dx + dy * dy;
  if (lengthSquared === 0) return null;

  let nearest = Infinity;
  let selected: string | null = null;
  for (const target of targets) {
    const ox = from.x - target.x;
    const oy = from.y - target.y;
    const c = ox * ox + oy * oy - target.radius * target.radius;
    const b = 2 * (ox * dx + oy * dy);
    const discriminant = b * b - 4 * lengthSquared * c;
    if (discriminant < 0) continue;
    const entry = c <= 0 ? 0 : (-b - Math.sqrt(discriminant)) / (2 * lengthSquared);
    if (entry >= 0 && entry <= 1 && entry < nearest) {
      nearest = entry;
      selected = target.id;
    }
  }
  return selected;
}
