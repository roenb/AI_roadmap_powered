/**
 * Implements tiered branching logic for survey questions.
 * Adapts complexity based on user role and engagement level.
 */
export interface Question {
  id: string;
  text: string;
  tier: "light" | "deep";
  segment: string[];
}

export class SurveyEngine {
  private questionBank: Question[];

  constructor(questions: Question[]) {
    this.questionBank = questions;
  }

  getQuestions(userType: string, isPremium: boolean): Question[] {
    // Anonymous/Light users get only the 'light' tier questions
    if (userType === "anonymous" && !isPremium) {
      return this.questionBank.filter((q) => q.tier === "light");
    }

    // Premium or identified users get full depth, filtered by seniority segment if applicable
    return this.questionBank.filter((q) => {
      if (isPremium) return true;
      return q.segment.includes(userType);
    });
  }
}
