import { act, cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { createElement } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { apiGet, apiPatch, apiPost } from "@/lib/api";
import { FruitSlashDemo } from "../../../features/fruit-slash/components/fruit-slash-demo";
import { FruitSlashGame } from "../../../features/fruit-slash/components/fruit-slash-game";
import { useHandCamera } from "../../../features/fruit-slash/hooks/use-hand-camera";
import type { GamificationAnswerResult, GameSession } from "../../../features/game/types";
import { ANSWER_RESULT, LESSON_SLUG, QUESTION, SESSION } from "../../../features/motion-quiz/tests/game-fixtures";

const harness = vi.hoisted(() => ({
  scenes: [] as { ready(): void; enabled: boolean }[],
  videoRef: { current: null as HTMLVideoElement | null },
  start: vi.fn(), stop: vi.fn(), resetPointer: vi.fn(),
}));
vi.mock("@/lib/api", () => ({ apiGet: vi.fn(), apiPost: vi.fn(), apiPatch: vi.fn() }));
vi.mock("@/components/markdown", () => ({ Markdown: ({ content }: { content: string }) => createElement("span", null, content) }));
vi.mock("next/image", () => ({ default: ({ src, alt }: { src: string; alt: string }) => createElement("img", { src, alt }) }));
vi.mock("../../../features/fruit-slash/hooks/use-hand-camera", () => ({
  useHandCamera: vi.fn(() => ({ videoRef: harness.videoRef, status: { phase: "idle", message: "Camera đang tắt." }, tracking: false,
    start: harness.start, stop: harness.stop, resetPointer: harness.resetPointer })),
}));
vi.mock("../../../features/fruit-slash/engine/fruit-scene", () => ({
  createFruitScene: (_phaser: unknown, _ids: string[], onSelect: (id: string) => void, onReady: (controls: unknown) => void) => class {
    constructor() {
      const controls = {
        enabled: false,
        ready() { onReady(controls); },
        setEnabled(enabled: boolean) { controls.enabled = enabled; },
        setHandMode() {}, updateHand() {},
        choose(id: string) { if (controls.enabled) onSelect(id); },
      };
      harness.scenes.push(controls);
    }
  },
}));
vi.mock("phaser", () => ({ default: {
  AUTO: 0, Scale: { FIT: 0, CENTER_BOTH: 0 },
  Game: class {
    constructor(config: { scene: (new () => unknown)[] }) { new config.scene[0](); }
    destroy() {}
  },
} }));

const clients: QueryClient[] = [];
function setup(unauthorized = false) {
  let active: GameSession | null = null;
  let resolve!: (result: GamificationAnswerResult) => void;
  const response = new Promise<GamificationAnswerResult>((done) => { resolve = done; });
  vi.mocked(apiGet).mockImplementation(async () => {
    if (unauthorized) throw Object.assign(new Error("Unauthorized"), { status: 401 });
    if (!active) throw Object.assign(new Error("Not found"), { status: 404 });
    return active;
  });
  vi.mocked(apiPost).mockImplementation(async () => { active = SESSION; return SESSION; });
  vi.mocked(apiPatch).mockImplementation(async () => {
    const result = await response;
    active = { ...SESSION, current_question: result.next_question, gamification: result.updated_gamification,
      current_question_index: result.updated_gamification.last_question_index, status: result.is_game_over ? "COMPLETED" : "IN_PROGRESS" };
    return result;
  });
  const client = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  clients.push(client);
  render(<QueryClientProvider client={client}><FruitSlashGame lessonSlug={LESSON_SLUG} lessonName="Bài học thật" /></QueryClientProvider>);
  return { resolve, user: userEvent.setup() };
}

async function startGame(user: ReturnType<typeof userEvent.setup>) {
  const start = await screen.findByRole("button", { name: "Bắt đầu" });
  await waitFor(() => expect(start).toBeEnabled());
  await user.click(start);
  await waitFor(() => expect(harness.scenes.length).toBeGreaterThan(0));
  act(() => { harness.scenes[harness.scenes.length - 1].ready(); });
  await waitFor(() => expect(screen.getByRole("button", { name: /Ngôn ngữ lập trình.*Chém quả màu cam/ })).toBeEnabled());
}

describe("fruit slash game screen", () => {
  beforeEach(() => { vi.clearAllMocks(); harness.scenes.length = 0; Object.defineProperty(document, "hidden", { value: false, configurable: true }); });
  afterEach(() => { cleanup(); clients.splice(0).forEach((client) => client.clear()); });

  it("waits for scene readiness and server grading, then advances automatically", async () => {
    const f = setup();
    await waitFor(() => expect(screen.getByRole("button", { name: "Bắt đầu" })).toBeEnabled());
    expect(apiPost).not.toHaveBeenCalled();
    await f.user.click(screen.getByRole("button", { name: "Bắt đầu" }));
    const option = await screen.findByRole("button", { name: /Ngôn ngữ lập trình.*Chém quả màu cam/ });
    expect(option).toBeDisabled();
    await waitFor(() => expect(harness.scenes.length).toBeGreaterThan(0));
    act(() => { harness.scenes[harness.scenes.length - 1].ready(); });
    await waitFor(() => expect(option).toBeEnabled());
    await f.user.click(option);
    expect(await screen.findByText("Đang lưu đáp án…")).toBeVisible();
    expect(apiPatch).toHaveBeenCalledWith(`/api/v1/game/sessions/${SESSION.id}/answers`, expect.objectContaining({ question_id: QUESTION.id, option_id: "db-option-1" }));
    expect(screen.queryByText(/Chính xác!/)).not.toBeInTheDocument();
    await act(async () => { f.resolve(ANSWER_RESULT); });
    expect(await screen.findByText("Chính xác! +123 điểm.")).toBeVisible();
    expect(option).toBeDisabled();
    await waitFor(() => expect(screen.getByText(ANSWER_RESULT.next_question!.content)).toBeVisible(), { timeout: 3000 });
    expect(apiPatch).toHaveBeenCalledTimes(1);
  });

  it("exit disables fruit input/camera and Continue resumes without creating another session", async () => {
    const f = setup();
    await startGame(f.user);
    const scene = harness.scenes[harness.scenes.length - 1];
    await f.user.click(screen.getByRole("button", { name: "Thoát màn hình chơi" }));
    await waitFor(() => expect(scene.enabled).toBe(false));
    expect(vi.mocked(useHandCamera).mock.calls.at(-1)?.[0]).toBe(false);
    await f.user.click(screen.getByRole("button", { name: "Tiếp tục" }));
    await waitFor(() => expect(scene.enabled).toBe(true));
    expect(apiPost).toHaveBeenCalledTimes(1);
    expect(apiPatch).not.toHaveBeenCalled();
  });

  it("an authentication error disables play and never displays practice questions", async () => {
    setup(true);
    expect(await screen.findByRole("alert")).toHaveTextContent("đăng nhập");
    expect(screen.getByRole("button", { name: "Bắt đầu" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Bật camera" })).toBeDisabled();
    expect(screen.queryByText("Thủ đô của Việt Nam là thành phố nào?")).not.toBeInTheDocument();
    expect(harness.scenes).toHaveLength(0);
    expect(apiPost).not.toHaveBeenCalled();
  });

it("offline demo plays with sample questions without a QueryClient or any game API requests", async () => {
  render(<FruitSlashDemo />);
  const user = userEvent.setup();
  const start = await screen.findByRole("button", { name: "Bắt đầu" });
  await waitFor(() => expect(start).toBeEnabled());
  await user.click(start);
  const option = await screen.findByRole("button", { name: /Hà Nội.*Chém quả màu cam/ });
  await waitFor(() => expect(harness.scenes.length).toBeGreaterThan(0));
  act(() => { harness.scenes[harness.scenes.length - 1].ready(); });
  await waitFor(() => expect(option).toBeEnabled());
  await user.click(option);
  expect(await screen.findByText("Chính xác! +10 điểm.")).toBeVisible();
  await waitFor(() => expect(screen.getByText("Hệ nhị phân sử dụng hai chữ số nào?")).toBeVisible(), { timeout: 3000 });
  expect(apiGet).not.toHaveBeenCalled();
  expect(apiPost).not.toHaveBeenCalled();
  expect(apiPatch).not.toHaveBeenCalled();
});

});
