/**
 * Overlay placement helpers — putting a graphic on V2+ over a finished cut.
 *
 * An overlay is judged differently from a ripple edit. A ripple edit is correct
 * when the timeline grows or shrinks by the expected amount; an overlay is
 * correct when NOTHING underneath it moved: the base picture track is
 * untouched, every audio track is untouched, and exactly the requested span
 * now sits on the overlay track.
 *
 * The audio rule matters most. Overwriting a video item that carries an audio
 * stream makes Premiere overwrite its linked audio too — onto the voice track.
 * Removing that audio afterwards leaves silence where the voice was, so the
 * only safe move is refusing media with an audio stream before placing it.
 */

import { execFile } from 'child_process';

/** Track fingerprint taken inside Premiere before and after the placement. */
export interface TrackSnapshot {
  index: number;
  clipCount: number;
  lastEnd: number;
  coveredSec: number;
}

export interface PlacedClip {
  start: number;
  end: number;
}

export interface OverlayCheckInput {
  /** Video track the overlay went onto (>= 1). */
  videoTrackIndex: number;
  timelineAt: number;
  spanSec: number;
  /** Sequence frame duration in seconds — placements snap to frames. */
  frameSec: number;
  videoBefore: TrackSnapshot[];
  videoAfter: TrackSnapshot[];
  audioBefore: TrackSnapshot[];
  audioAfter: TrackSnapshot[];
  /** Clips on the overlay track after placement. */
  overlayClips: PlacedClip[];
}

const EPS = 0.0005;

function sameTrack(a: TrackSnapshot | undefined, b: TrackSnapshot | undefined): boolean {
  if (!a || !b) return a === b;
  return a.clipCount === b.clipCount
    && Math.abs(a.lastEnd - b.lastEnd) <= EPS
    && Math.abs(a.coveredSec - b.coveredSec) <= EPS;
}

/**
 * Problems with an overlay placement, measured from before/after snapshots.
 * Empty array = the overlay landed and nothing else moved.
 */
export function checkOverlayPlacement(input: OverlayCheckInput): string[] {
  const problems: string[] = [];
  const tol = Math.max(input.frameSec, 0.001) + EPS;

  // Every track other than the overlay track must be byte-for-byte the same.
  for (const before of input.videoBefore) {
    if (before.index === input.videoTrackIndex) continue;
    const after = input.videoAfter.find((t) => t.index === before.index);
    if (!sameTrack(before, after)) {
      problems.push(`V${before.index + 1} changed (clips ${before.clipCount}→${after?.clipCount ?? '?'}, end ${before.lastEnd.toFixed(3)}→${after?.lastEnd.toFixed(3) ?? '?'})`);
    }
  }
  for (const before of input.audioBefore) {
    const after = input.audioAfter.find((t) => t.index === before.index);
    if (!sameTrack(before, after)) {
      problems.push(`A${before.index + 1} changed (clips ${before.clipCount}→${after?.clipCount ?? '?'}, covered ${before.coveredSec.toFixed(3)}→${after?.coveredSec.toFixed(3) ?? '?'}s) - linked audio was placed`);
    }
  }
  if (input.audioAfter.length !== input.audioBefore.length) {
    problems.push(`audio track count changed ${input.audioBefore.length}→${input.audioAfter.length}`);
  }

  // The requested span must exist on the overlay track.
  const wantStart = input.timelineAt;
  const wantEnd = input.timelineAt + input.spanSec;
  const hit = input.overlayClips.find(
    (c) => Math.abs(c.start - wantStart) <= tol && Math.abs(c.end - wantEnd) <= tol,
  );
  if (!hit) {
    const near = input.overlayClips.find((c) => Math.abs(c.start - wantStart) <= tol);
    problems.push(near
      ? `overlay placed but length is ${(near.end - near.start).toFixed(3)}s, expected ${input.spanSec.toFixed(3)}s`
      : `no clip found on V${input.videoTrackIndex + 1} at ${wantStart.toFixed(3)}s`);
  }

  return problems;
}

const IMAGE_EXT = /\.(png|jpe?g|gif|tiff?|psd|bmp|webp|ai|eps)$/i;

/**
 * Whether a media file carries an audio stream. `null` when it cannot be
 * determined (ffprobe missing) — the caller then relies on the post-check.
 */
export function hasAudioStream(filePath: string, ffprobe = process.env.FFPROBE_PATH || 'ffprobe'): Promise<boolean | null> {
  if (IMAGE_EXT.test(filePath)) return Promise.resolve(false);
  return new Promise((resolve) => {
    execFile(
      ffprobe,
      ['-v', 'error', '-select_streams', 'a', '-show_entries', 'stream=index', '-of', 'csv=p=0', filePath],
      { timeout: 15000 },
      (err, stdout) => {
        if (err) { resolve(null); return; }
        resolve(stdout.trim().length > 0);
      },
    );
  });
}
