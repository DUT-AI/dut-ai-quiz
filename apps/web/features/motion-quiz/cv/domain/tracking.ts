import type { PoseFrameResult } from '@/features/motion-quiz/contracts';

export function hasTrackedAction(frame: PoseFrameResult): boolean {
  return frame.trackingStatus === 'tracking' && frame.detectedAction !== null;
}
