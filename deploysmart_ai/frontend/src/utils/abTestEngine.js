import { apiClient } from "./apiClient";
import { useAuth } from "../context/AuthContext";
import { useMemo, useCallback, useEffect } from 'react';

// Minimal AB Test Engine structure to resolve the import trace

const getAbTestGroups = (userId) => {
  // Placeholder logic
  if (userId && userId.startsWith("premium")) {
    return ["PREMIUM_TEST", "GROUP_B"];
  }
  return ["FREE_TEST", "GROUP_A"];
};

const logExperiment = (userId, experimentName, groupName) => {
  console.log(
    `[AB Test] User ${userId} assigned to ${groupName} for ${experimentName}`,
  );
  // Using apiClient named export to satisfy the error
  // if (apiClient) { apiClient.post('/analytics/abtest/log', { userId, experimentName, groupName }); }
};

export const useABTest = (experimentName) => {
  // Context import adjusted for standard Next.js structure if alias missing
  const { user } = useAuth() || {};
  const userId = user?.user_id;

  // Use Memo to prevent re-running logic on every render
  const groups = useMemo(() => getAbTestGroups(userId), [userId]);

  const isInGroup = useCallback(
    (groupName) => groups.includes(groupName),
    [groups],
  );

  // Log the first time a user enters the experiment
  useEffect(() => {
    if (userId) {
      logExperiment(userId, experimentName, groups[0] || "NONE");
    }
  }, [userId, experimentName, groups]);

  return {
    groups,
    isInGroup,
  };
};

export { getAbTestGroups, logExperiment };