import React from "react";
import { usePersona } from "@/hooks/usePersona";
export default function ForecastDashboard() {
  const { persona } = usePersona();
  return (
    <section>
      <h2>Your AI Forecast</h2>
      <p>
        {persona.forecastNarrative ??
          "Complete the survey to generate your forecast."}
      </p>
    </section>
  );
}
