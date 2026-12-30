import { expect, test } from "@playwright/test";
import { firstSlashHit } from "../../features/fruit-slash/engine/slash-collision";

test("fast slash hits even when both endpoints are outside the fruit", () => {
  expect(firstSlashHit({ x: 0, y: 0 }, { x: 100, y: 0 }, [
    { id: "A", x: 50, y: 0, radius: 10 },
  ])).toBe("A");
});

test("one slash chooses the first fruit along its direction, not array order", () => {
  const fruits = [{ id: "B", x: 80, y: 0, radius: 10 }, { id: "A", x: 30, y: 0, radius: 10 }];
  expect(firstSlashHit({ x: 0, y: 0 }, { x: 100, y: 0 }, fruits)).toBe("A");
  expect(firstSlashHit({ x: 100, y: 0 }, { x: 0, y: 0 }, fruits)).toBe("B");
});

test("a miss or a fruit beyond the finite slash does not select anything", () => {
  const fruits = [{ id: "A", x: 50, y: 0, radius: 10 }];
  expect(firstSlashHit({ x: 0, y: 11 }, { x: 100, y: 11 }, fruits)).toBeNull();
  expect(firstSlashHit({ x: 0, y: 0 }, { x: 39, y: 0 }, fruits)).toBeNull();
});

test("stationary click does not slice but movement from inside a fruit does", () => {
  const fruits = [{ id: "A", x: 50, y: 0, radius: 10 }];
  expect(firstSlashHit({ x: 50, y: 0 }, { x: 50, y: 0 }, fruits)).toBeNull();
  expect(firstSlashHit({ x: 50, y: 0 }, { x: 70, y: 0 }, fruits)).toBe("A");
});

test("a tangent slash counts as a hit", () => {
  expect(firstSlashHit({ x: 0, y: 10 }, { x: 100, y: 10 }, [
    { id: "A", x: 50, y: 0, radius: 10 },
  ])).toBe("A");
});
