import type { GameObjects } from "phaser";
import type { Point } from "./slash-collision";

interface TrailPoint extends Point { time: number; stroke: number; color: number }
const LIFETIME_MS = 450;
const MAX_LENGTH = 340;

/** Visual history only: hit detection continues to use the original input segment. */
export class SlashTrail {
  private points: TrailPoint[] = [];
  private stroke = 0;

  constructor(private readonly graphics: GameObjects.Graphics) {}

  breakStroke() { this.stroke++; }

  clear() {
    this.points = [];
    this.breakStroke();
    this.graphics.clear();
  }

  add(from: Point, to: Point, time: number, color: number) {
    const distance = Math.hypot(to.x - from.x, to.y - from.y);
    if (distance < 1) return;
    const last = this.points[this.points.length - 1];
    const continuous = last && last.stroke === this.stroke && last.color === color &&
      time - last.time < 100 && Math.hypot(last.x - from.x, last.y - from.y) < 24;
    if (!continuous) {
      this.breakStroke();
      this.points.push({ ...from, time: time - 16, stroke: this.stroke, color });
    }
    const duration = continuous ? Math.min(80, time - last.time) : 16;
    const steps = Math.min(32, Math.max(1, Math.ceil(distance / 10)));
    for (let index = 1; index <= steps; index++) {
      const t = index / steps;
      this.points.push({
        x: from.x + (to.x - from.x) * t, y: from.y + (to.y - from.y) * t,
        time: time - duration * (1 - t), stroke: this.stroke, color,
      });
    }
    this.points = this.points.filter((point) => time - point.time <= LIFETIME_MS).slice(-48);
    let length = 0;
    for (let index = this.points.length - 1; index > 0; index--) {
      const a = this.points[index];
      const b = this.points[index - 1];
      if (a.stroke === b.stroke) length += Math.hypot(a.x - b.x, a.y - b.y);
      if (length > MAX_LENGTH) { this.points = this.points.slice(index); break; }
    }
  }

  update(time: number) {
    this.points = this.points.filter((point) => time - point.time <= LIFETIME_MS);
    this.graphics.clear();
    let start = 0;
    while (start < this.points.length) {
      let end = start + 1;
      while (end < this.points.length && this.points[end].stroke === this.points[start].stroke) end++;
      if (end - start >= 2) this.drawStroke(this.points.slice(start, end), time);
      start = end;
    }
  }

  private drawStroke(points: TrailPoint[], time: number) {
    const smooth: TrailPoint[] = [];
    for (let index = 0; index < points.length - 1; index++) {
      const a = points[Math.max(0, index - 1)];
      const b = points[index];
      const c = points[index + 1];
      const d = points[Math.min(points.length - 1, index + 2)];
      for (let step = 0; step < 3; step++) {
        const t = step / 3;
        const curve = (p0: number, p1: number, p2: number, p3: number) => 0.5 * (
          2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t +
          (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t
        );
        smooth.push({ ...b, x: curve(a.x, b.x, c.x, d.x), y: curve(a.y, b.y, c.y, d.y), time: b.time + (c.time - b.time) * t });
      }
    }
    const head = points[points.length - 1];
    smooth.push(head);
    const fade = Math.max(0, 1 - (time - head.time) / LIFETIME_MS);
    // Dark edge stays visible on bright camera images; cyan glow works on dark ones.
    for (const layer of [
      { width: 16, color: 0x082f49, alpha: 0.6 },
      { width: 14, color: head.color, alpha: 0.4 },
      { width: 9, color: head.color, alpha: 1 },
      { width: 4.5, color: 0xffffff, alpha: 1 },
    ]) {
      const left: Point[] = [];
      const right: Point[] = [];
      smooth.forEach((point, index) => {
        const before = smooth[Math.max(0, index - 1)];
        const after = smooth[Math.min(smooth.length - 1, index + 1)];
        const dx = after.x - before.x;
        const dy = after.y - before.y;
        const length = Math.hypot(dx, dy) || 1;
        const ageFade = Math.max(0, 1 - (time - point.time) / LIFETIME_MS);
        const taper = Math.pow(index / (smooth.length - 1), 0.65);
        const width = layer.width * taper * ageFade;
        left.push({ x: point.x - dy / length * width, y: point.y + dx / length * width });
        right.push({ x: point.x + dy / length * width, y: point.y - dx / length * width });
      });
      this.graphics.fillStyle(layer.color, layer.alpha * fade);
      const outline = [...left, ...right.reverse()];
      this.graphics.beginPath();
      this.graphics.moveTo(outline[0].x, outline[0].y);
      for (let index = 1; index < outline.length; index++) {
        this.graphics.lineTo(outline[index].x, outline[index].y);
      }
      this.graphics.closePath();
      this.graphics.fillPath();
    }
    this.graphics.fillStyle(head.color, 0.4 * fade).fillCircle(head.x, head.y, 14 * fade);
    this.graphics.fillStyle(0xffffff, fade).fillCircle(head.x, head.y, 4.2 * fade);
  }
}
