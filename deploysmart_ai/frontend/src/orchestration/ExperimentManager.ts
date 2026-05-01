export type ExperimentVariant = "A" | "B";

export class ExperimentManager {
  assignVariant(userId: string | null): ExperimentVariant {
    if (!userId) return "A";
    const hash = userId.split("").reduce((a, c) => a + c.charCodeAt(0), 0);
    return hash % 2 === 0 ? "A" : "B";
  }
}
