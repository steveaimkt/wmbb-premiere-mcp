/**
 * Unit tests for overlay placement checks.
 *
 * An overlay that silently overwrote the voice track is the failure this guards
 * against, so the audio cases are pinned down without Premiere in the loop.
 */

import { checkOverlayPlacement, hasAudioStream, TrackSnapshot } from '../../utils/overlayPlacement.js';

const t = (index: number, clipCount: number, lastEnd: number, coveredSec: number): TrackSnapshot =>
  ({ index, clipCount, lastEnd, coveredSec });

const base = {
  videoTrackIndex: 1,
  timelineAt: 30,
  spanSec: 6,
  frameSec: 1 / 30,
  videoBefore: [t(0, 40, 600, 600), t(1, 0, 0, 0)],
  audioBefore: [t(0, 40, 600, 600)],
};

describe('checkOverlayPlacement', () => {
  it('passes when only the overlay track changed', () => {
    const problems = checkOverlayPlacement({
      ...base,
      videoAfter: [t(0, 40, 600, 600), t(1, 1, 36, 6)],
      audioAfter: [t(0, 40, 600, 600)],
      overlayClips: [{ start: 30, end: 36 }],
    });
    expect(problems).toEqual([]);
  });

  it('flags linked audio landing on the voice track', () => {
    const problems = checkOverlayPlacement({
      ...base,
      videoAfter: [t(0, 40, 600, 600), t(1, 1, 36, 6)],
      // overwrite split the voice clip: one more clip, same coverage
      audioAfter: [t(0, 42, 600, 600)],
      overlayClips: [{ start: 30, end: 36 }],
    });
    expect(problems.some((p) => p.startsWith('A1 changed'))).toBe(true);
  });

  it('flags a change to the base picture track', () => {
    const problems = checkOverlayPlacement({
      ...base,
      videoAfter: [t(0, 41, 600, 600), t(1, 1, 36, 6)],
      audioAfter: [t(0, 40, 600, 600)],
      overlayClips: [{ start: 30, end: 36 }],
    });
    expect(problems.some((p) => p.startsWith('V1 changed'))).toBe(true);
  });

  it('tolerates frame snapping on the overlay span', () => {
    const problems = checkOverlayPlacement({
      ...base,
      videoAfter: [t(0, 40, 600, 600), t(1, 1, 36.02, 6.02)],
      audioAfter: [t(0, 40, 600, 600)],
      overlayClips: [{ start: 30.0, end: 36.02 }],
    });
    expect(problems).toEqual([]);
  });

  it('reports a wrong length when the clip is there but short', () => {
    const problems = checkOverlayPlacement({
      ...base,
      videoAfter: [t(0, 40, 600, 600), t(1, 1, 35, 5)],
      audioAfter: [t(0, 40, 600, 600)],
      overlayClips: [{ start: 30, end: 35 }],
    });
    expect(problems[0]).toContain('length is 5.000s');
  });

  it('reports a missing clip', () => {
    const problems = checkOverlayPlacement({
      ...base,
      videoAfter: [t(0, 40, 600, 600), t(1, 0, 0, 0)],
      audioAfter: [t(0, 40, 600, 600)],
      overlayClips: [],
    });
    expect(problems[0]).toContain('no clip found on V2');
  });
});

describe('hasAudioStream', () => {
  it('treats still images as silent without probing', async () => {
    await expect(hasAudioStream('/x/card.png', '/nonexistent/ffprobe')).resolves.toBe(false);
  });

  it('returns null when ffprobe cannot run', async () => {
    await expect(hasAudioStream('/x/clip.mp4', '/nonexistent/ffprobe')).resolves.toBeNull();
  });
});
