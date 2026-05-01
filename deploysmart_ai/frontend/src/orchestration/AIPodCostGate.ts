/**
 * Enterprise Orchestration: Dynamic Context Resolver.
 * Resolves the effective job and severity for the AI Pod based on session state.
 */

interface UserContext {
  user_id?: string;
  occupation?: string;
  subscription?: string;
  invite_metadata?: { job?: string; severity?: string };
}

/**
 * Resolves the final parameters for the Forecast session.
 * Prioritizes deep metadata for personalized anonymous exploration.
 */
export const resolveSessionContext = (
  user: UserContext | null,
  uiJob?: string,
  uiSeverity?: string,
) => {
  const resolvedJob =
    user?.invite_metadata?.job || user?.occupation || uiJob || "soft_dev";

  const resolvedSeverity =
    user?.invite_metadata?.severity || uiSeverity || "baseline";

  return {
    job: resolvedJob.toLowerCase().replace(/\\s+/g, "_"),
    severity: resolvedSeverity,
  };
};

export const isAIPodAllowed = (
  user: UserContext | null | undefined,
): boolean => {
  if (!user || user.user_id === "anonymous") return true;
  return user.subscription === "PREMIUM" || user.subscription === "ENTERPRISE";
};

export const calculateUserHash = (
  user: UserContext | null | undefined,
): number => {
  const id = user?.user_id ?? "anonymous_guest";
  // Geometric safety guard for split()
  return (id || "")
    .split("")
    .reduce((acc, char) => acc + char.charCodeAt(0), 0);
};
