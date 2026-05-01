export interface NewsletterJob {
  email: string;
  personaSummary: string;
  scheduledFor: string;
}

export class NewsletterScheduler {
  scheduleWeekly(email: string, personaSummary: string): NewsletterJob {
    const scheduledFor = new Date(
      Date.now() + 7 * 24 * 60 * 60 * 1000,
    ).toISOString();

    return {
      email,
      personaSummary,
      scheduledFor,
    };
  }
}
