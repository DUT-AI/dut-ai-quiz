import type * as PhaserTypes from "phaser";
import type { HandPointerFrame } from "../cv/hand-pointer";
import { createFruitChoices, FRUIT_SPRITES } from "../fruit-catalog";
import { firstSlashHit, type Point } from "./slash-collision";
import { SlashTrail } from "./slash-trail";

export interface FruitSceneControls {
  choose(optionId: string): void;
  setHandMode(enabled: boolean): void;
  setEnabled(enabled: boolean): void;
  updateHand(frame: HandPointerFrame): void;
}

interface FlyingFruit {
  id: string;
  optionId: string;
  image: PhaserTypes.GameObjects.Image;
  object: PhaserTypes.GameObjects.Container;
  spawnX: number;
  spin: number;
  velocityX: number;
  velocityY: number;
  launchAt: number;
  color: number;
}

export function createFruitScene(
  Phaser: typeof PhaserTypes,
  optionIds: readonly string[],
  onSelect: (optionId: string) => void,
  onReady: (controls: FruitSceneControls) => void,
  onError: (message: string) => void,
) {
  return class FruitScene extends Phaser.Scene implements FruitSceneControls {
    private fruits: FlyingFruit[] = [];
    private assetLoadFailed = false;
    private trail!: SlashTrail;
    private previousPoint: Point | null = null;
    private activePointerId: number | null = null;
    private locked = false;
    private inputEnabled = false;
    private nextWaveAt = Infinity;
    private handMode = false;
    private handCursor!: PhaserTypes.GameObjects.Arc;
    private handSeenAt: number | null = null;

    constructor() { super("FruitScene"); }

    preload() {
      this.load.once("loaderror", () => { this.assetLoadFailed = true; });
      FRUIT_SPRITES.forEach((sprite) => this.load.image(sprite.key, sprite.path));
    }

    create() {
      if (this.assetLoadFailed) {
        onError("Không tải được bộ ảnh hoa quả. Hãy thử tải lại sân chơi.");
        return;
      }
      this.add.text(480, 32, "CHÉM QUẢ CÓ MÀU TƯƠNG ỨNG VỚI ĐÁP ÁN", {
        fontFamily: "Arial", fontSize: "18px", color: "#cbd5e1",
      }).setOrigin(0.5);

      this.fruits = createFruitChoices(optionIds).map((choice) => {
        const color = Number.parseInt(choice.color.slice(1), 16);
        const halo = this.add.circle(0, 4, 45, color, 0.08).setStrokeStyle(2, color, 0.65);
        const image = this.add.image(0, 0, choice.sprite.key).setDisplaySize(120, 120);
        return {
          id: choice.id, optionId: choice.optionId, image, color,
          spawnX: 480, spin: 0, velocityX: 0, velocityY: 0, launchAt: Infinity,
          object: this.add.container(480, 610, [halo, image]).setVisible(false),
        };
      });
      this.trail = new SlashTrail(this.add.graphics().setDepth(18));
      this.prepareWave();
      this.handCursor = this.add.circle(0, 0, 7, 0xffffff, 1)
        .setStrokeStyle(3, 0x22d3ee).setDepth(20).setVisible(false);

      this.input.on("pointerdown", (pointer: PhaserTypes.Input.Pointer) => {
        if (!this.inputEnabled || this.locked || this.handMode || !pointer.leftButtonDown() || this.activePointerId !== null) return;
        this.activePointerId = pointer.id;
        this.previousPoint = { x: pointer.x, y: pointer.y };
      });
      this.input.on("pointermove", (pointer: PhaserTypes.Input.Pointer) => {
        if (!this.inputEnabled || this.locked || this.handMode || pointer.id !== this.activePointerId) return;
        if (!pointer.leftButtonDown()) { this.resetSlash(); return; }
        const previous = this.previousPoint;
        const current = { x: pointer.x, y: pointer.y };
        if (!previous) { this.previousPoint = current; return; }
        if (Phaser.Math.Distance.Between(previous.x, previous.y, current.x, current.y) < 4) return;
        this.previousPoint = current;
        this.sliceBetween(previous, current);
      });
      this.input.on("pointerup", (pointer: PhaserTypes.Input.Pointer) => {
        if (pointer.id === this.activePointerId) this.resetSlash();
      });
      this.input.on("gameout", this.resetSlash, this);
      this.game.events.on(Phaser.Core.Events.BLUR, this.resetSlash, this);
      this.events.once(Phaser.Scenes.Events.SHUTDOWN, () => {
        this.game.events.off(Phaser.Core.Events.BLUR, this.resetSlash, this);
      });
      onReady(this);
    }

    setEnabled(enabled: boolean) {
      if (this.inputEnabled === enabled) return;
      this.inputEnabled = enabled;
      this.resetSlash();
      this.handCursor.setVisible(false);
      this.handSeenAt = null;
      if (enabled) { this.trail.clear(); this.prepareWave(); }
    }

    setHandMode(enabled: boolean) {
      if (this.handMode === enabled) return;
      this.handMode = enabled;
      this.handSeenAt = null;
      this.resetSlash();
      this.handCursor.setVisible(false);
      this.trail.clear();
    }

    updateHand(frame: HandPointerFrame) {
      if (!this.inputEnabled || !this.handMode || this.locked || !frame.cursor) {
        this.handCursor.setVisible(false);
        this.handSeenAt = null;
        this.trail.breakStroke();
        return;
      }
      const movement = frame.motion ?? frame.slash;
      if (movement) this.trail.add(movement.from, movement.to, this.time.now, 0x22d3ee);
      else this.trail.breakStroke();
      this.handCursor.setPosition(frame.cursor.x, frame.cursor.y).setVisible(true);
      if (this.handSeenAt === null) this.handSeenAt = this.time.now;
      // Also warm up on each new question, even when the camera stays on.
      if (frame.slash && this.time.now - this.handSeenAt >= 220) {
        this.checkHit(frame.slash.from, frame.slash.to);
      }
    }

    private sliceBetween(from: Point, to: Point, color = 0x38bdf8) {
      this.trail.add(from, to, this.time.now, color);
      this.checkHit(from, to);
    }

    private checkHit(from: Point, to: Point) {
      const selected = firstSlashHit(from, to, this.fruits
        .filter((fruit) => fruit.object.visible)
        .map((fruit) => ({ id: fruit.id, x: fruit.object.x, y: fruit.object.y, radius: 46 })));
      const fruit = this.fruits.find((item) => item.id === selected);
      if (fruit) this.selectFruit(fruit);
    }

    private prepareWave() {
      // Eight different fruits, two per answer color; reshuffle each wave.
      const spawnSlots = Phaser.Utils.Array.Shuffle(this.fruits.map((_, index) => 110 + index * 740 / (this.fruits.length - 1)));
      this.nextWaveAt = Infinity;
      this.fruits.forEach((fruit, index) => {
        fruit.spawnX = spawnSlots[index] + Phaser.Math.Between(-20, 20);
        // Independent throws scatter around the board without a shared target.
        fruit.velocityX = Phaser.Math.Between(-220, 220);
        fruit.velocityY = -Phaser.Math.Between(780, 1000);
        fruit.spin = Phaser.Math.FloatBetween(-0.65, 0.65);
        fruit.launchAt = this.time.now + Phaser.Math.Between(0, 950);
        fruit.object.setVisible(false).setDepth(Phaser.Math.Between(0, 3));
      });
    }

    private resetSlash() {
      this.trail?.breakStroke();
      this.previousPoint = null;
      this.activePointerId = null;
    }

    choose(optionId: string) {
      const selected = this.fruits.find((fruit) => fruit.optionId === optionId && fruit.object.visible)
        ?? this.fruits.find((fruit) => fruit.optionId === optionId);
      if (selected) this.selectFruit(selected);
    }

    private selectFruit(selected: FlyingFruit) {
      if (!this.inputEnabled || this.locked) return;
      // Lock before notifying React: a long slash can cross several fruits.
      this.locked = true;
      this.handCursor.setVisible(false);
      this.handSeenAt = null;
      this.resetSlash();
      this.fruits.forEach((fruit) => fruit.object.setAlpha(0.25));
      if (selected.object.visible) {
        selected.object.setVisible(false);
        this.splashFruit(selected);
      }
      onSelect(selected.optionId);
    }

    private splashFruit(fruit: FlyingFruit) {
      const { x, y, rotation } = fruit.object;
      const frame = fruit.image.frame;
      // Texture crops are rendered as two flying pieces; source art stays intact.
      for (const direction of [-1, 1]) {
        const piece = this.add.image(x, y, fruit.image.texture.key)
          .setDisplaySize(120, 120).setRotation(rotation).setDepth(12);
        piece.setCrop(direction < 0 ? 0 : frame.width / 2, 0, frame.width / 2, frame.height);
        this.tweens.add({
          targets: piece, x: x + direction * 65, y: y + 90,
          rotation: rotation + direction * 0.8, alpha: 0, duration: 650,
          ease: "Quad.easeOut", onComplete: () => { piece.destroy(); },
        });
      }
      for (let index = 0; index < 12; index++) {
        const drop = this.add.circle(x, y, Phaser.Math.Between(3, 7), fruit.color).setDepth(13);
        this.tweens.add({
          targets: drop, x: x + Phaser.Math.Between(-100, 100), y: y + Phaser.Math.Between(-75, 85),
          alpha: 0, scaleX: 0.2, scaleY: 0.2, duration: Phaser.Math.Between(350, 600),
          onComplete: () => { drop.destroy(); },
        });
      }
    }

    update(_time: number, delta: number) {
      if (!this.trail) return;
      this.trail.update(this.time.now);
      if (!this.inputEnabled || this.locked) return;
      if (this.time.now >= this.nextWaveAt) this.prepareWave();
      // Slow the whole trajectory by 20% while preserving its height and shape.
      const dt = Math.min(delta, 50) / 1000 * 0.8;
      for (const fruit of this.fruits) {
        if (!fruit.object.visible) {
          if (this.time.now < fruit.launchAt) continue;
          fruit.object.setPosition(fruit.spawnX, 610)
            .setRotation(Phaser.Math.FloatBetween(-0.2, 0.2)).setVisible(true);
        }
        fruit.velocityY += 1000 * dt;
        fruit.object.x += fruit.velocityX * dt;
        fruit.object.y += fruit.velocityY * dt;
        fruit.object.rotation += fruit.spin * dt;
        // Keep fast diagonal throws inside the playable area on the way down.
        if (fruit.object.x < 70) {
          fruit.object.x = 70;
          fruit.velocityX = Math.abs(fruit.velocityX);
        } else if (fruit.object.x > 890) {
          fruit.object.x = 890;
          fruit.velocityX = -Math.abs(fruit.velocityX);
        }
        if (fruit.object.y > 650 && fruit.velocityY > 0) {
          fruit.object.setVisible(false);
          fruit.launchAt = Infinity;
        }
      }
      if (!Number.isFinite(this.nextWaveAt) && this.fruits.every(
        (fruit) => !fruit.object.visible && !Number.isFinite(fruit.launchAt),
      )) {
        this.nextWaveAt = this.time.now + Phaser.Math.Between(250, 400);
      }
    }
  };
}
