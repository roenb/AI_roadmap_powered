// deploysmart_ai_web_src/frontend/config/readiness_questions.ts

/**
 * Type definition for a single block of readiness questions.
 * This structure resolves the second error in ReadinessForm.tsx.
 */
export interface QuestionBlockType {
  id: string;
  titleKey: string;
  questions: {
    id: string;
    textKey: string;
    type: "radio" | "text";
    options?: { value: string; labelKey: string }[];
  }[];
}

/**
 * Dummy readiness questions used for the form structure.
 * Replace with actual questions when available.
 */
export const questionBlocks: QuestionBlockType[] = [
  {
    id: "block1",
    titleKey: "readiness.block1.title",
    questions: [
      {
        id: "q1_data_availability",
        textKey: "readiness.q1.text",
        type: "radio",
        options: [
          { value: "high", labelKey: "readiness.q1.opt.high" },
          { value: "medium", labelKey: "readiness.q1.opt.medium" },
          { value: "low", labelKey: "readiness.q1.opt.low" },
        ],
      },
      {
        id: "q2_automation_scope",
        textKey: "readiness.q2.text",
        type: "text",
      },
    ],
  },
  {
    id: "block2",
    titleKey: "readiness.block2.title",
    questions: [
      {
        id: "q3_team_skill",
        textKey: "readiness.q3.text",
        type: "radio",
        options: [
          { value: "expert", labelKey: "readiness.q3.opt.expert" },
          { value: "basic", labelKey: "readiness.q3.opt.basic" },
          { value: "none", labelKey: "readiness.q3.opt.none" },
        ],
      },
    ],
  },
];
