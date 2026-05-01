/**
 * Automated Reskilling Plan Generator.
 * Compares current task sets against future 'Smart Job' tasks to find the delta.
 */
export const buildReskillPlan = (currentSkills: string[], evolution: any) => {
  const targetTasks = evolution.keyTasks;
  const skillDelta = targetTasks.filter(
    (task: string) => !currentSkills.includes(task),
  );

  return {
    roadmap: [
      {
        phase: "Phase 1: Foundation (0-6 Months)",
        focus: "Augmentation Basics",
        tasks: skillDelta.slice(0, 1),
        action: "Master the AI tools relevant to your current output.",
      },
      {
        phase: "Phase 2: Transition (6-18 Months)",
        focus: "Role Evolution",
        tasks: skillDelta.slice(1, 3),
        action: "Pivot toward orchestration and strategic AI oversight.",
      },
    ],
    summary: `Your transition to ${evolution.targetRole} requires focusing on ${skillDelta.length} key emerging domains.`,
  };
};
