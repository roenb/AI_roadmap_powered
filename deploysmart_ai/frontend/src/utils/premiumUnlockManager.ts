/**
 * Manages feature gating based on user session status.
 * Integrates Lottery, Referrals, and LinkedIn Auth states.
 */
export interface UserSession {
  lotteryWinner: boolean;
  inviteUnlock: boolean;
  linkedin: boolean;
  careerLevel: "entry" | "mid" | "senior" | "exec";
}

export const canAccessPremium = (session: UserSession | null): boolean => {
  if (!session) return false;
  // Premium is unlocked if any of the growth mechanics are satisfied
  return session.lotteryWinner || session.inviteUnlock || session.linkedin;
};

export const getFeatureTier = (session: UserSession | null): string => {
  if (!session) return "anonymous";
  if (session.linkedin && session.careerLevel === "exec")
    return "executive_premium";
  if (canAccessPremium(session)) return "premium";
  return "basic";
};
