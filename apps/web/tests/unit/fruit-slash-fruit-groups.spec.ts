import { expect, test } from "@playwright/test";
import { createFruitChoices, FRUIT_GROUPS, FRUIT_SPRITES } from "../../features/fruit-slash/fruit-catalog";
import { readFileSync } from "node:fs";
import { join } from "node:path";

test("different fruit types in one color group resolve to the same actual answer ID", () => {
  const ids = ["db-answer-one", "db-answer-two", "db-answer-three", "db-answer-four"];
  const choices = createFruitChoices(ids);
  expect(choices).toHaveLength(8);
  expect(new Set(choices.map((fruit) => fruit.id)).size).toBe(8);
  ids.forEach((optionId, index) => {
    const group = choices.filter((fruit) => fruit.optionId === optionId);
    expect(group.map((fruit) => fruit.sprite.key)).toEqual(FRUIT_GROUPS[index].fruits.map((sprite) => sprite.key));
    expect(new Set(group.map((fruit) => fruit.color))).toEqual(new Set([FRUIT_GROUPS[index].color]));
  });
});

test("rejects ambiguous or incomplete color-to-answer mappings", () => {
  expect(() => createFruitChoices(["same", "same", "third", "fourth"])).toThrow();
  expect(() => createFruitChoices(["one", "two", "three"])).toThrow();
  expect(() => createFruitChoices(["one", "two", "three", " "])).toThrow();
});

test("all fruit sprites are shipped locally as PNGs with an alpha channel", () => {
  expect(new Set(FRUIT_SPRITES.map((sprite) => sprite.key)).size).toBe(FRUIT_SPRITES.length);
  for (const sprite of FRUIT_SPRITES) {
    const png = readFileSync(join(process.cwd(), "public", sprite.path));
    expect(png.subarray(0, 8).toString("hex")).toBe("89504e470d0a1a0a");
    expect(png[25]).toBe(6); // PNG RGBA color type.
  }
});
