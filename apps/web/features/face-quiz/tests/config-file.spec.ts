import { expect, test } from "@playwright/test";
import { parseConfig, restoreStoredConfig, serializeConfig } from "../config/config-file";
import { defaultConfig } from "../config/recognition";

test("tested default thresholds and configuration survive an export/import round trip", () => {
  const config = defaultConfig();
  expect(config.thresholds).toEqual({
    smile: { enter: .6, release: .5, holdMs: 1000 },
    mouthOpen: { enter: .45, release: .3, holdMs: 1000 },
    wink: { enter: .25, release: .2, holdMs: 1000 },
    browRaise: { enter: .60, release: .50, holdMs: 1000 },
  });
  config.weights.jaw = .75;
  expect(parseConfig(serializeConfig(config))).toEqual(config);
});

test("old saved defaults upgrade D while custom settings and explicit file imports are preserved", () => {
  const config = defaultConfig();
  config.thresholds.smile.enter = .72;
  config.thresholds.browRaise = { enter: .45, release: .35, holdMs: 900 };
  const old = JSON.stringify({ format: "face-quiz-recognition", version: 1, config });
  const restored = restoreStoredConfig(old);
  expect(restored.config.thresholds.browRaise).toEqual({ enter: .6, release: .5, holdMs: 1000 });
  expect(restored.config.thresholds.smile.enter).toBe(.72);
  expect(parseConfig(old).thresholds.browRaise.enter).toBe(.45);
  expect(restoreStoredConfig(serializeConfig(config)).config.thresholds.browRaise.enter).toBe(.45);
  config.thresholds.browRaise.enter = .55;
  const custom = JSON.stringify({ format: "face-quiz-recognition", version: 1, config });
  expect(restoreStoredConfig(custom).config.thresholds.browRaise.enter).toBe(.55);
});

test("revision 2 stored settings receive one-second holds once", () => {
  const config = defaultConfig();
  config.thresholds.smile.holdMs = 600;
  config.thresholds.mouthOpen.holdMs = 600;
  config.thresholds.wink.holdMs = 750;
  config.thresholds.browRaise.holdMs = 800;
  config.thresholds.smile.enter = .72;
  const old = JSON.stringify({ format: "face-quiz-recognition", version: 1, defaultRevision: 2, config });
  const restored = restoreStoredConfig(old);
  expect(Object.values(restored.config.thresholds).map(value => value.holdMs)).toEqual([1000, 1000, 1000, 1000]);
  expect(restored.config.thresholds.smile.enter).toBe(.72);
  restored.config.thresholds.wink.holdMs = 1200;
  const saved = serializeConfig(restored.config);
  expect(restoreStoredConfig(saved).migrated).toBe(false);
  expect(restoreStoredConfig(saved).config.thresholds.wink.holdMs).toBe(1200);
  expect(parseConfig(old).thresholds.wink.holdMs).toBe(750);
});
test("invalid JSON, unsupported version, missing fields and unexpected properties are rejected", () => {
  expect(() => parseConfig("{bad")).toThrow("JSON");
  for (const mutate of [
    (file: Record<string, unknown>) => { file.version = 2; },
    (file: Record<string, unknown>) => { delete file.config; },
    (file: Record<string, unknown>) => { file.extra = true; },
  ]) {
    const file = JSON.parse(serializeConfig(defaultConfig()));
    mutate(file);
    expect(() => parseConfig(JSON.stringify(file))).toThrow();
  }
  const file = JSON.parse(serializeConfig(defaultConfig()));
  delete file.config.weights.jaw;
  expect(() => parseConfig(JSON.stringify(file))).toThrow();
});
test("wrong types and invalid numeric ranges never produce a usable config", () => {
  for (const value of [null, "0.4", -1, 0, 2, 1e400]) {
    const file = JSON.parse(serializeConfig(defaultConfig()));
    file.config.alpha = value;
    expect(() => parseConfig(JSON.stringify(file))).toThrow();
  }
  const config = defaultConfig();
  config.thresholds.wink.release = .3;
  expect(() => parseConfig(JSON.stringify({ format: "face-quiz-recognition", version: 1, config }))).toThrow();
});
test("oversized files are rejected and exported weights must be complete and valid", () => {
  expect(() => parseConfig(" ".repeat(65537))).toThrow("64 KB");
  const config = defaultConfig();
  config.weights.innerBrow = NaN;
  expect(() => serializeConfig(config)).toThrow();
});
