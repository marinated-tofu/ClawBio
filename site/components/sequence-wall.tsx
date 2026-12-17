"use client";

import { useRef } from "react";
import type { RefObject } from "react";

import { AsciiGrid, useAsciiColors } from "@/lib/ascii";
import type {
  AsciiColor,
  AsciiGridDrawContext,
  AsciiHandle,
  Rgba,
} from "@/lib/ascii";

const BASES = "ACGT";

/** A stable pseudo-random value in [0, 1) for two integers. */
const hash2 = (a: number, b: number) => {
  let h = Math.imul(a | 0, 0x27d4eb2d) ^ Math.imul(b | 0, 0x165667b1);
  h = Math.imul(h ^ (h >>> 15), 0x85ebca6b);
  h = Math.imul(h ^ (h >>> 13), 0xc2b2ae35);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
};

const smooth = (t: number) => t * t * (3 - 2 * t);

/** Smooth value noise in [0, 1], feature size about 1 unit. */
const noise2 = (x: number, y: number) => {
  const xi = Math.floor(x);
  const yi = Math.floor(y);
  const u = smooth(x - xi);
  const v = smooth(y - yi);
  const a = hash2(xi, yi);
  const b = hash2(xi + 1, yi);
  const c = hash2(xi, yi + 1);
  const d = hash2(xi + 1, yi + 1);
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
};

const smoothstep = (edge0: number, edge1: number, x: number) => {
  const t = Math.min(1, Math.max(0, (x - edge0) / (edge1 - edge0)));
  return t * t * (3 - 2 * t);
};

/** Signed distance from a point to a rounded box, all in px. */
const boxDistance = (
  px: number,
  py: number,
  box: DOMRectReadOnly,
  radius: number
) => {
  const cx = box.x + box.width / 2;
  const cy = box.y + box.height / 2;
  const dx = Math.abs(px - cx) - box.width / 2 + radius;
  const dy = Math.abs(py - cy) - box.height / 2 + radius;
  const outside = Math.hypot(Math.max(dx, 0), Math.max(dy, 0));
  return outside + Math.min(Math.max(dx, dy), 0) - radius;
};

const toBytes = ([r, g, b]: Rgba, alpha: number) =>
  [
    Math.round(r * 255),
    Math.round(g * 255),
    Math.round(b * 255),
    Math.round(Math.min(1, Math.max(0, alpha)) * 255),
  ] as const;

export interface SequenceWallProps {
  /** Glyph colour of the reads. Default `"ink"` (the theme's primary). */
  ink?: AsciiColor;
  /** Colour of the variant column, where reads disagree with the rest. Default `"--chart-3"`. */
  variant?: AsciiColor;
  /** Cell height in CSS px. Default 14. */
  cell?: number;
  /** Time multiplier for the drift. Default 1. */
  speed?: number;
  /** How much of the wall is lit, 0 to 1. Default 0.85. */
  intensity?: number;
  /** An element to keep clear: its box (plus `clearPadding`) stays empty. */
  clear?: RefObject<HTMLElement | null>;
  /** Extra empty space around `clear`, in CSS px. Default 24. */
  clearPadding?: number;
  /** The frame drawn under reduced motion, in seconds. Default 40. */
  stillTime?: number;
  /** `false` holds a still frame. Default `true`. */
  animate?: boolean;
  /** Filled with a handle for export. */
  handle?: RefObject<AsciiHandle | null>;
  className?: string;
}

/**
 * A wall of DNA reads: rows of A, C, G and T that slide sideways at their
 * own pace, broken into read-length runs like a sequencer pileup. Soft
 * bands of coverage drift across it, and one column marks a variant where
 * some reads carry a different base. Draws real glyphs on an AsciiGrid.
 */
export const SequenceWall = ({
  ink = "ink",
  variant = "--chart-3",
  cell = 14,
  speed = 1,
  intensity = 0.85,
  clear,
  clearPadding = 24,
  stillTime = 40,
  animate = true,
  handle,
  className,
}: SequenceWallProps) => {
  const rootRef = useRef<HTMLDivElement>(null);
  const colors = useAsciiColors(rootRef, [ink, variant] as const);

  const draw = ({ frame, columns, rows, time, metrics }: AsciiGridDrawContext) => {
    if (!colors) {
      return;
    }
    const [inkColor, variantColor] = colors;
    const root = rootRef.current;
    const host = root?.getBoundingClientRect();
    const target = clear?.current?.getBoundingClientRect();
    const box =
      host && target
        ? new DOMRect(
            target.left - host.left - clearPadding,
            target.top - host.top - clearPadding,
            target.width + clearPadding * 2,
            target.height + clearPadding * 2
          )
        : null;
    const fadeWidth = metrics.height * 3;

    // One variant column, about a fifth in from the right, kept off the text.
    const variantColumn = Math.floor(columns * 0.82);

    for (let y = 0; y < rows; y++) {
      // Each row is a read stream with its own pace and direction.
      const pace = 0.35 + hash2(y, 7) * 0.9;
      const direction = hash2(y, 11) < 0.5 ? -1 : 1;
      const offset = Math.floor(time * pace * direction + hash2(y, 3) * 1000);
      const v = y / Math.max(rows - 1, 1);
      const rowLit = 0.55 + 0.45 * hash2(y, 19);
      const carriesVariant = hash2(y, 23) < 0.45;

      for (let x = 0; x < columns; x++) {
        const s = x + offset;
        // Reads are runs of 18 to 48 bases with short gaps between them.
        const readIndex = Math.floor(s / 32);
        const within = s - readIndex * 32;
        const readLength = 18 + Math.floor(hash2(y, readIndex) * 30);
        if (within >= Math.min(readLength, 30)) {
          continue;
        }

        // Coverage: slow bands drifting across the wall.
        const u = x / Math.max(columns - 1, 1);
        const coverage = noise2(
          u * 4 + time * 0.035,
          v * 3 - time * 0.02
        );
        let tone = smoothstep(0.26, 0.74, coverage) * rowLit * intensity;
        const isVariant = x === variantColumn && carriesVariant;
        if (isVariant) {
          // The variant column stays lit wherever a read covers it.
          tone = Math.max(tone, 0.75);
        }

        // Clear ground behind the headline, and fade at the bottom edge.
        if (box) {
          const px = (x + 0.5) * metrics.width;
          const py = (y + 0.5) * metrics.height;
          tone *= smoothstep(0, fadeWidth, boxDistance(px, py, box, 16));
        }
        tone *= smoothstep(0, 0.18, 1 - v);
        if (tone < 0.06) {
          continue;
        }

        let base = BASES[Math.floor(hash2(y * 131 + 5, s) * 4)];
        let color = inkColor;
        if (isVariant) {
          // The alternate allele: the next base along, in the variant colour.
          base = BASES[(BASES.indexOf(base) + 1) % 4];
          color = variantColor;
        }
        frame.put(x, y, base, toBytes(color, 0.18 + 0.82 * tone));
      }
    }
  };

  return (
    <AsciiGrid
      ref={rootRef}
      draw={draw}
      cell={cell}
      colored
      speed={speed}
      animate={animate}
      fps={12}
      stillTime={stillTime}
      handle={handle}
      className={className}
    />
  );
};
