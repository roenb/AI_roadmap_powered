import { PersonaSnapshot } from "./PersonaManager";
export class StorytellingForecastEngine {
  generate(persona: PersonaSnapshot): string {
    const risk = persona.surveyResponses?.automationRisk ?? "unknown";
    return `As a ${persona.occupation}, your future trajectory indicates a ${risk} level of disruption. Strategic adaptation, AI augmentation, and continuous skill development will define your resilience.`;
  }
}
