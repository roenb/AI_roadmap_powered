export interface SurveyDelta {
  timestamp: string;
  changes: Record<string, any>;
}

export class SurveyDeltaTracker {
  private history: SurveyDelta[] = [];

  recordDelta(changes: Record<string, any>): void {
    this.history.push({
      timestamp: new Date().toISOString(),
      changes,
    });
  }

  getHistory(): SurveyDelta[] {
    return [...this.history];
  }
}
