import React from "react";
import { useAIPodGovernance } from "@/hooks/useAIPodGovernance";
export default function ChatAssistant() {
  const { canStartPod, maxTokens } = useAIPodGovernance();
  if (!canStartPod) {
    return <div>AI Assistant is not available for your account.</div>;
  }
  return (
    <div>
      <p>AI Assistant Active</p>
      <p>Token budget: {maxTokens}</p>
    </div>
  );
}
