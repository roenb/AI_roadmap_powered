export interface AIPodSession {
  sessionId: string;
  userId: string | null;
  startedAt: string;
  completedAt?: string;
  tokensUsed: number;
  status: "running" | "completed" | "failed";
}
export class AIPodSessionManager {
  private active: AIPodSession | null = null;
  start(userId: string | null): AIPodSession {
    if (this.active) return this.active;
    this.active = {
      sessionId: crypto.randomUUID(),
      userId,
      startedAt: new Date().toISOString(),
      tokensUsed: 0,
      status: "running",
    };
    return this.active;
  }
  complete(tokensUsed: number): void {
    if (!this.active) return;
    this.active.tokensUsed += tokensUsed;
    this.active.completedAt = new Date().toISOString();
    this.active.status = "completed";
  }
  fail(): void {
    if (this.active) this.active.status = "failed";
  }
  getSession(): AIPodSession | null {
    return this.active;
  }
}
