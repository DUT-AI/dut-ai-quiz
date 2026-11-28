import type { ActionId } from "../contracts";

export const ACTION_GUIDES: Record<ActionId, { name: string; instruction: string }> = {
  ACT_01: { name: "Chữ Y", instruction: "Giơ hai tay hình chữ Y" },
  ACT_02: { name: "Nghiêng trái", instruction: "Nghiêng người sang trái" },
  ACT_03: { name: "Nghiêng phải", instruction: "Nghiêng người sang phải" },
  ACT_04: { name: "Trái tim", instruction: "Tạo trái tim trên đầu" },
  ACT_05: { name: "Khoanh tay", instruction: "Khoanh tay trước ngực" },
  ACT_06: { name: "Chào", instruction: "Đưa tay phải lên trán để chào" },
  ACT_07: { name: "Dab", instruction: "Một tay duỗi chéo, tay kia gập qua mặt" },
  ACT_08: { name: "Suy nghĩ", instruction: "Đặt một tay dưới cằm" },
};
