import { expect, test } from "@playwright/test";
import { createFaceController } from "../application/face-controller";
import { defaultConfig, validateConfig, type Expression } from "../config/recognition";
import { REQUIRED_CHANNELS, scoreExpressions } from "../domain/face-scoring";

function features(overrides: Record<string, number> = {}) {
  return { ...Object.fromEntries(REQUIRED_CHANNELS.map(name => [name, 0])), ...overrides };
}
const gestures: Record<Expression, Record<string, number>> = {
  smile: features({ mouthSmileLeft: 1, mouthSmileRight: 1, cheekSquintLeft: 1, cheekSquintRight: 1, jawOpen: .9 }),
  mouthOpen: features({ jawOpen: 1 }),
  wink: features({ eyeBlinkLeft: 1 }),
  browRaise: features({ browInnerUp: 1, browOuterUpLeft: 1, browOuterUpRight: 1 }),
};
function harness(fps = 30) {
  const config = defaultConfig();
  const controller = createFaceController(config);
  let timestamp = 0;
  function frame(scores = features(), faces = 1) {
    timestamp += 1000 / fps;
    return controller.update({ scores, faces, capturedAt: timestamp, inferenceMs: 5 });
  }
  function neutral() { for (let i = 0; i < fps; i++) frame(); }
  return { config, controller, frame, neutral };
}
for (const fps of [15, 20, 30]) {
  for (const expression of ["smile", "mouthOpen", "wink", "browRaise"] as Expression[]) {
    test(`${expression} confirms once with continuous hold at ${fps} FPS`, () => {
      const h = harness(fps);
      h.neutral();
      let events = 0;
      let label: Expression | null = null;
      for (let i = 0; i < fps * 3; i++) {
        const result = h.frame(gestures[expression]);
        if (result.justConfirmed) { events++; label = result.candidate; }
      }
      expect(events).toBe(1);
      expect(label).toBe(expression);
    });
  }
}
test("either eye works, simultaneous blink is rejected and open-mouth smile favors A", () => {
  const config = defaultConfig();
  expect(scoreExpressions(features({ eyeBlinkRight: 1 }), config).wink).toBe(1);
  expect(scoreExpressions(features({ eyeBlinkRight: 1, eyeBlinkLeft: 1 }), config).wink).toBe(0);
  const scores = scoreExpressions(gestures.smile, config);
  expect(scores.smile).toBeGreaterThan(scores.mouthOpen);
});
test("ambiguous mouth opening with raised eyebrows starts no hold", () => {
  const h = harness();
  h.neutral();
  const mixed = features({ jawOpen: 1, browInnerUp: .93, browOuterUpLeft: .93, browOuterUpRight: .93 });
  for (let i = 0; i < 90; i++) expect(h.frame(mixed).justConfirmed).toBe(false);
  expect(h.frame(mixed).candidate).toBeNull();
});
test("raw release cancels a hold even when EMA still contains smile", () => {
  const h = harness();
  h.neutral();
  for (let i = 0; i < 12; i++) h.frame(gestures.smile);
  const released = h.frame();
  expect(released.phase).toBe("ready");
  expect(released.progress).toBe(0);
  expect(released.justConfirmed).toBe(false);
});
test("hysteresis maintains A at 0.55, below the entry threshold", () => {
  const h = harness();
  h.neutral();
  for (let i = 0; i < 5; i++) h.frame(gestures.smile);
  for (let i = 0; i < 10; i++) {
    const result = h.frame(features({ mouthSmileLeft: .55, mouthSmileRight: .55, cheekSquintLeft: .55, cheekSquintRight: .55 }));
    expect(result.phase).toBe("holding");
  }
});
test("face loss, multiple faces and invalid features clear progress", () => {
  for (const invalid of [
    { faces: 0, scores: features() },
    { faces: 2, scores: features() },
    { faces: 1, scores: {} },
    { faces: 1, scores: features({ jawOpen: NaN }) },
    { faces: 1, scores: features({ jawOpen: 2 }) },
  ]) {
    const h = harness();
    h.neutral();
    for (let i = 0; i < 10; i++) h.frame(gestures.wink);
    expect(h.frame(invalid.scores, invalid.faces).phase).toBe("waiting");
    for (let i = 0; i < 60; i++) expect(h.frame(gestures.wink).justConfirmed).toBe(false);
  }
});
test("timestamps cannot advance twice, stale data and gaps reset", () => {
  const h = harness();
  h.neutral();
  const frame = { scores: gestures.wink, faces: 1, capturedAt: 1200, inferenceMs: 5 };
  const start = h.controller.update(frame);
  expect(start.phase).toBe("waiting"); // gap from neutral requires fresh rest
  expect(h.controller.update(frame).justConfirmed).toBe(false);
  expect(h.controller.update({ ...frame, capturedAt: 1300 }, 1500).phase).toBe("waiting");
});
test("confirmation requires neutral before another gesture and reset re-arms safely", () => {
  const h = harness();
  h.neutral();
  for (let i = 0; i < 60; i++) h.frame(gestures.wink);
  for (let i = 0; i < 60; i++) expect(h.frame(gestures.mouthOpen).justConfirmed).toBe(false);
  h.neutral();
  let count = 0;
  for (let i = 0; i < 60; i++) if (h.frame(gestures.mouthOpen).justConfirmed) count++;
  expect(count).toBe(1);
  h.controller.reset();
  expect(h.frame(gestures.smile).phase).toBe("waiting");
});
test("invalid settings cannot enter controller", () => {
  const config = defaultConfig();
  config.thresholds.smile.release = .8;
  expect(() => validateConfig(config)).toThrow();
  config.thresholds.smile.release = .5;
  config.alpha = 0;
  expect(() => createFaceController(config)).toThrow();
});

test("tested low-intensity wink and mouth opening work with the tuned defaults", () => {
  for (const gesture of [
    { name: "wink", scores: features({ eyeBlinkLeft: .31 }) },
    { name: "mouthOpen", scores: features({ jawOpen: .51 / .9 }) },
  ]) {
    const h = harness();
    h.neutral();
    const confirmations = [];
    for (let i = 0; i < 90; i++) {
      const result = h.frame(gesture.scores);
      if (result.justConfirmed) confirmations.push(result.candidate);
    }
    expect(confirmations).toEqual([gesture.name]);
  }
});

test("brief unilateral blink cannot confirm with the lowered wink threshold", () => {
  const h = harness();
  h.neutral();
  for (let i = 0; i < 5; i++) expect(h.frame(gestures.wink).justConfirmed).toBe(false);
  for (let i = 0; i < 30; i++) expect(h.frame().justConfirmed).toBe(false);
});

for (const expression of ["smile", "mouthOpen", "wink", "browRaise"] as Expression[]) {
  test(`${expression} requires the full 1000 ms hold`, () => {
    const config = defaultConfig();
    config.alpha = 1;
    const controller = createFaceController(config);
    const update = (capturedAt: number, scores = features()) =>
      controller.update({ faces: 1, scores, capturedAt, inferenceMs: 1 });
    for (const timestamp of [0, 100, 200, 300]) update(timestamp);
    expect(update(400, gestures[expression]).phase).toBe("holding");
    for (let timestamp = 500; timestamp <= 1300; timestamp += 100) {
      expect(update(timestamp, gestures[expression]).justConfirmed).toBe(false);
    }
    expect(update(1400, gestures[expression]).justConfirmed).toBe(true);
    expect(update(1500, gestures[expression]).justConfirmed).toBe(false);
  });
}
