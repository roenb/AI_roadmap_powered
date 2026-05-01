import React from "react";
import { useProjectAutomation } from "@/hooks/useProjectAutomation";
export default function ProjectAutomationStatus() {
  const { automationStatus, automationMessages, runAutomation } =
    useProjectAutomation();
  return (
    <div>
      <h3>Automation Status: {automationStatus}</h3>
      <button onClick={runAutomation} disabled={automationStatus === "running"}>
        Run Automation
      </button>
      <ul>
        {automationMessages.map((m, i) => (
          <li key={i}>{m}</li>
        ))}
      </ul>
    </div>
  );
}
