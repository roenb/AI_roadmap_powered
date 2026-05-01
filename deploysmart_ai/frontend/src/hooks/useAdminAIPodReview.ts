import { useEffect, useState } from "react";
export interface ReviewedSession {
  sessionId: string;
  userId: string | null;
  tokensUsed: number;
  status: string;
  completedAt?: string;
}
export function useAdminAIPodReview() {
  const [sessions, setSessions] = useState<ReviewedSession[]>([]);
  useEffect(() => {
    fetch("/api/admin/ai-pod-sessions")
      .then((r) => r.json())
      .then(setSessions)
      .catch(() => setSessions([]));
  }, []);
  return { sessions };
}
