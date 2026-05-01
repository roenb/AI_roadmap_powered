// src/types/progress.ts

export type ProgressDetailType = "error" | "success" | "info" | "warning";

export interface ProgressDetail {
  step: string;
  data: any;
  type: ProgressDetailType;
}
