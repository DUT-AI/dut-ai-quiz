import "@testing-library/jest-dom/vitest";

// Bật chế độ act() của React 18 cho @testing-library/react.
(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;
