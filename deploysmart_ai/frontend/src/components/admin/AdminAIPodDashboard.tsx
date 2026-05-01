import React from "react";
import { useAdminAIPodReview } from "@/hooks/useAdminAIPodReview";
export default function AdminAIPodDashboard() {
  const { sessions } = useAdminAIPodReview();
  return (
    <div>
      <h2>AI-Pod Sessions</h2>
      <table>
        <thead>
          <tr>
            <th>Session</th>
            <th>User</th>
            <th>Tokens</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody>
          {sessions.map((s) => (
            <tr key={s.sessionId}>
              <td>{s.sessionId}</td>
              <td>{s.userId ?? "anon"}</td>
              <td>{s.tokensUsed}</td>
              <td>{s.status}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
