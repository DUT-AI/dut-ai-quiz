export interface FruitSprite {
  key: string;
  name: string;
  path: string;
}

export interface FruitGroup {
  name: string;
  color: string;
  textColor: string;
  fruits: readonly FruitSprite[];
}

/** Position, artwork and answer identity are independent: only the group chooses an answer. */
export const FRUIT_GROUPS: readonly FruitGroup[] = [
  {
    name: "cam", color: "#fb851c", textColor: "#271405",
    fruits: [
      { key: "orange", name: "Cam", path: "/assets/fruit-slash/orange.png" },
      { key: "tangerine", name: "Quýt", path: "/assets/fruit-slash/tangerine.png" },
    ],
  },
  {
    name: "xanh lá", color: "#72d83c", textColor: "#112509",
    fruits: [
      { key: "pomelo", name: "Bưởi", path: "/assets/fruit-slash/pomelo.png" },
      { key: "lime", name: "Chanh xanh", path: "/assets/fruit-slash/lime.png" },
    ],
  },
  {
    name: "vàng", color: "#f9d536", textColor: "#292006",
    fruits: [
      { key: "banana", name: "Chuối", path: "/assets/fruit-slash/banana.png" },
      { key: "lemon", name: "Chanh vàng", path: "/assets/fruit-slash/lemon.png" },
    ],
  },
  {
    name: "tím", color: "#a83fce", textColor: "#ffffff",
    fruits: [
      { key: "grapes", name: "Nho", path: "/assets/fruit-slash/grapes.png" },
      { key: "mangosteen", name: "Măng cụt", path: "/assets/fruit-slash/mangosteen.png" },
    ],
  },
];

export const FRUIT_SPRITES = FRUIT_GROUPS.flatMap((group) => group.fruits);

export function createFruitChoices(optionIds: readonly string[]) {
  if (optionIds.length !== FRUIT_GROUPS.length || new Set(optionIds).size !== optionIds.length || optionIds.some((id) => !id.trim())) {
    throw new Error("Cần bốn đáp án có ID khác nhau để ghép với bốn nhóm màu hoa quả.");
  }
  return optionIds.flatMap((optionId, index) => FRUIT_GROUPS[index].fruits.map((sprite) => ({
    id: `${optionId}:${sprite.key}`, optionId, sprite, color: FRUIT_GROUPS[index].color,
  })));
}
