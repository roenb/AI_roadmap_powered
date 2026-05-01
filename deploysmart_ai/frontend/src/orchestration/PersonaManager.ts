export interface PersonaSnapshot {
  userId: string | null;
  occupation: string;
  surveyResponses: Record<string, any>;
  forecastNarrative: string | null;
  trustLevel: string;
  lastUpdated: string;
}
export class PersonaManager {
  private persona: PersonaSnapshot;
  constructor(initial: PersonaSnapshot) {
    this.persona = initial;
  }
  updateSurveyResponses(responses: Record<string, any>): void {
    this.persona.surveyResponses = {
      ...this.persona.surveyResponses,
      ...responses,
    };
    this.touch();
  }
  updateForecastNarrative(narrative: string): void {
    this.persona.forecastNarrative = narrative;
    this.touch();
  }
  getSnapshot(): PersonaSnapshot {
    return { ...this.persona };
  }
  private touch(): void {
    this.persona.lastUpdated = new Date().toISOString();
  }
}
