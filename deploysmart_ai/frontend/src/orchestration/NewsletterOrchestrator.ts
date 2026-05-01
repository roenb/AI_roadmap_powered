export interface NewsletterEvent {
  email: string;
  personaSummary: string;
  scheduledFor: string;
}
export class NewsletterOrchestrator {
  schedule(email: string, personaSummary: string): NewsletterEvent {
    return {
      email,
      personaSummary,
      scheduledFor: new Date(Date.now() + 7 * 86400000).toISOString(),
    };
  }
}
