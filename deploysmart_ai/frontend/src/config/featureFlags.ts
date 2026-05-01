export interface FeatureFlags {
  projectAutomationEnabled: boolean;
  aiPodEnabled: boolean;
  narrativeExperimentsEnabled: boolean;
  adminOverridesEnabled: boolean;
}

export function resolveFeatureFlags(): FeatureFlags {
  return {
    projectAutomationEnabled:
      process.env.NEXT_PUBLIC_TOOL_AUTOMATION_ENABLED === "true",
    aiPodEnabled: process.env.NEXT_PUBLIC_AI_POD_ENABLED === "true",
    narrativeExperimentsEnabled:
      process.env.NEXT_PUBLIC_NARRATIVE_EXPERIMENTS === "true",
    adminOverridesEnabled: process.env.NEXT_PUBLIC_ADMIN_OVERRIDES === "true",
  };
}
