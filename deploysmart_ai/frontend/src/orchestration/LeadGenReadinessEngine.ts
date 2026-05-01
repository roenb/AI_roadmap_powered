export interface LeadGenResult {
  readinessScore: number;
  summary: string;
}
export class LeadGenReadinessEngine {
  evaluate(responses: Record<string, any>): LeadGenResult {
    const score = Math.min(100, Object.keys(responses).length * 10);
    return {
      readinessScore: score,
      summary:
        "Your readiness score reflects your engagement with AI transformation signals and preparedness to adapt.",
    };
  }
}
