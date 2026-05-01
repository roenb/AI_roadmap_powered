/**
 * Aggregates individual forecast data into organizational/team-level insights.
 * Triggered when 3+ users from the same domain are detected.
 */
export const aggregateByOrganization = (users: any[]) => {
  const orgGroups: Record<string, any[]> = {};

  users.forEach((user) => {
    const domain = user.email.split("@")[1];
    if (!orgGroups[domain]) orgGroups[domain] = [];
    orgGroups[domain].push(user);
  });

  const teamInsights = Object.keys(orgGroups).map((domain) => {
    const group = orgGroups[domain];
    if (group.length < 3) return null;

    return {
      domain,
      headcount: group.length,
      avgReadiness:
        group.reduce((acc, u) => acc + u.readinessScore, 0) / group.length,
      roleDistribution: group.map((u) => u.smartJobTitle),
      isTeamViewUnlocked: true,
    };
  });

  return teamInsights.filter((insight) => insight !== null);
};
