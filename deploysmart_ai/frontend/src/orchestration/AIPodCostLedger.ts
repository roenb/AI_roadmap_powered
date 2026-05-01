export interface CostEntry {
  sessionId: string;
  tokensUsed: number;
  costUsd: number;
  timestamp: string;
}

export class AIPodCostLedger {
  private entries: CostEntry[] = [];

  record(sessionId: string, tokensUsed: number, costUsd: number): void {
    this.entries.push({
      sessionId,
      tokensUsed,
      costUsd,
      timestamp: new Date().toISOString(),
    });
  }

  getTotalCost(): number {
    return this.entries.reduce((sum, e) => sum + e.costUsd, 0);
  }

  getEntries(): CostEntry[] {
    return [...this.entries];
  }
}
