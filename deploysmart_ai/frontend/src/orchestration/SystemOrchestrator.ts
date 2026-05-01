import { PersonaManager, PersonaSnapshot } from "./PersonaManager";
import { AIPodSessionManager } from "./AIPodSessionManager";
import { StorytellingForecastEngine } from "./StorytellingForecastEngine";
import { LeadGenReadinessEngine } from "./LeadGenReadinessEngine";
import { NewsletterOrchestrator } from "./NewsletterOrchestrator";
export class SystemOrchestrator {
  private persona: PersonaManager;
  private pod = new AIPodSessionManager();
  private forecast = new StorytellingForecastEngine();
  private leadGen = new LeadGenReadinessEngine();
  private newsletter = new NewsletterOrchestrator();
  constructor(initialPersona: PersonaSnapshot) {
    this.persona = new PersonaManager(initialPersona);
  }
  updateSurvey(responses: Record<string, any>) {
    this.persona.updateSurveyResponses(responses);
  }
  runForecast(): string {
    const narrative = this.forecast.generate(this.persona.getSnapshot());
    this.persona.updateForecastNarrative(narrative);
    return narrative;
  }
  runLeadGen(responses: Record<string, any>) {
    return this.leadGen.evaluate(responses);
  }
  startAIPod(userId: string | null) {
    return this.pod.start(userId);
  }
  completeAIPod(tokensUsed: number) {
    this.pod.complete(tokensUsed);
  }
  scheduleNewsletter(email: string) {
    return this.newsletter.schedule(
      email,
      this.persona.getSnapshot().forecastNarrative ?? "",
    );
  }
  getPersona() {
    return this.persona.getSnapshot();
  }
}
