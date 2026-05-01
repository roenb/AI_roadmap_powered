import React, { useState } from "react";
import { useSystemOrchestrator } from "@/orchestration/SystemOrchestratorContext";

export default function ForecastLeadForm() {
  const orchestrator = useSystemOrchestrator();
  const [email, setEmail] = useState("");

  const handleSubmit = (e) => {
    e.preventDefault();
    orchestrator.scheduleWeeklyNewsletter(email);
    alert("Thanks! You will receive weekly updates.");
  };

  return (
    <form onSubmit={handleSubmit}>
      <input
        type="email"
        placeholder="Your email"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        required
      />
      <button type="submit">Get Weekly Forecast Updates</button>
    </form>
  );
}
