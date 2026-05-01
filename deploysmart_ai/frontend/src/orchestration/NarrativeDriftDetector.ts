export interface DriftSignal {
  detected: boolean;
  reason?: string;
}

export class NarrativeDriftDetector {
  private lastNarrative: string | null = null;

  check(newNarrative: string): DriftSignal {
    if (!this.lastNarrative) {
      this.lastNarrative = newNarrative;
      return { detected: false };
    }

    const divergence = Math.abs(
      newNarrative.length - this.lastNarrative.length,
    );

    if (divergence > 200) {
      return {
        detected: true,
        reason: "Narrative divergence exceeds acceptable threshold",
      };
    }

    this.lastNarrative = newNarrative;
    return { detected: false };
  }
}
