export function useFeatureAccess() {
  if (typeof window === "undefined") {
    return {
      plan: "FREE",
      apiRateLimit: 0,
      remainingCalls: 0,
      allFeatureDefinitions: {},
      flags: {},
    };
  }
  try {
    const raw = localStorage.getItem("feature_flags");
    const flags = raw ? JSON.parse(raw) : {};
    return {
      plan: flags.plan || "FREE",
      apiRateLimit: flags.apiRateLimit || 0,
      remainingCalls: flags.remainingCalls || 0,
      allFeatureDefinitions: flags.definitions || {},
      flags,
    };
  } catch {
    return {
      plan: "FREE",
      apiRateLimit: 0,
      remainingCalls: 0,
      allFeatureDefinitions: {},
      flags: {},
    };
  }
}
