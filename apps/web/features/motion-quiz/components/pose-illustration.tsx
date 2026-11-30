import type { ActionId } from "../contracts";

const ARM_PATHS: Partial<Record<ActionId, string>> = {
  ACT_01: "M48 51 30 34 19 15 M48 51 66 34 77 15",
  ACT_02: "M39 51 22 60 12 47 M39 51 60 39 69 26",
  ACT_03: "M39 51 22 60 12 47 M39 51 60 39 69 26",
  ACT_04: "M48 51 25 35 28 16 39 12 48 23 M48 51 71 35 68 16 57 12 48 23",
  ACT_05: "M48 51 29 58 57 67 M48 51 67 58 39 67",
  ACT_06: "M48 51 29 60 28 35 42 27 M48 51 65 70 67 85",
  ACT_07: "M48 51 24 35 7 24 M48 51 68 40 49 33",
  ACT_08: "M48 51 29 65 41 77 M48 51 65 65 50 43",
};

export function PoseIllustration({ action = "ACT_01", className }: { action?: ActionId; className?: string }) {
  const leaning = action === "ACT_02" || action === "ACT_03";
  // Match the mirrored camera preview: the player's right is screen-right.
  const mirrored = action === "ACT_03" || action === "ACT_06";
  return (
    <svg viewBox="0 0 96 128" fill="none" className={className} aria-hidden="true">
      <g transform={mirrored ? "translate(96 0) scale(-1 1)" : undefined}>
      <circle cx={leaning ? 33 : 48} cy="35" r="9" fill="currentColor" fillOpacity=".12" stroke="currentColor" strokeWidth="4" />
      <g stroke="currentColor" strokeWidth="5" strokeLinecap="round" strokeLinejoin="round">
        <path d={leaning ? "M39 47 48 84 31 115 M48 84 65 115" : "M48 47V84 M48 84 29 115 M48 84 67 115"} />
        <path d={ARM_PATHS[action] ?? ARM_PATHS.ACT_01} />
      </g>
      <g fill="currentColor">
        <circle cx={leaning ? 39 : 48} cy="51" r="4" />
        <circle cx="48" cy="84" r="4" />
      </g>
      </g>
    </svg>
  );
}
