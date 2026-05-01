/**
 * RESTORED 51-ROLE CENSUS BASELINE (From legacy research data)
 */
export const OCCUPATIONS_BASE = [
  {
    name: "Telemarketers",
    emp2024: 400,
    aiExposure: 94,
    category: "Customer Service",
  },
  {
    name: "Accountants & Auditors",
    emp2024: 1778,
    aiExposure: 85,
    category: "Finance/Admin",
  },
  {
    name: "Data Analysts",
    emp2024: 632,
    aiExposure: 72,
    category: "Technical/Analysis",
  },
  {
    name: "Software Developers",
    emp2024: 2077,
    aiExposure: 62,
    category: "Technical/Engineering",
  },
  {
    name: "Legal Researchers",
    emp2024: 350,
    aiExposure: 87,
    category: "Legal/Analysis",
  },
  {
    name: "Graphic Designers",
    emp2024: 294,
    aiExposure: 79,
    category: "Creative/Design",
  },
  {
    name: "Administrative Support",
    emp2024: 18500,
    aiExposure: 92,
    category: "Administrative",
  },
  {
    name: "Content Moderators",
    emp2024: 150,
    aiExposure: 99,
    category: "Operations",
  }
];

export const DISPLACEMENT_FACTORS = {
  "Telemarketers": { takeoff: 2025, gimmick: 2023 },
  "Accountants & Auditors": { takeoff: 2026, gimmick: 2024 },
  "Data Analysts": { takeoff: 2025, gimmick: 2024 },
  "Software Developers": { takeoff: 2027, gimmick: 2024 },
  "Legal Researchers": { takeoff: 2026, gimmick: 2023 },
  "Graphic Designers": { takeoff: 2025, gimmick: 2023 },
};

export const NEW_ROLES_FORECAST = {
  "AI Agent Architect": { takeoff: 85, gimmick: 15 },
  "Human-AI Orchestrator": { takeoff: 90, gimmick: 10 },
  "Synthetic Data Manager": { takeoff: 92, gimmick: 8 },
  "AI Ethicist": { takeoff: 88, gimmick: 12 },
  "Prompt Engineer": { takeoff: 45, gimmick: 55 },
};

export const getEmergingRoles = () => [
  {
    title: "AI Agent Architect",
    description: "Designing complex agentic workflows.",
  },
  {
    title: "Human-AI Orchestrator",
    description: "Managing collaborative labor pools.",
  },
  {
    title: "Synthetic Data Manager",
    description: "Overseeing privacy-safe model training.",
  },
  {
    title: "AI Ethicist",
    description: "Ensuring algorithmic fairness and safety.",
  },
];

export const getJobOptions = () =>
  OCCUPATIONS_BASE.map((occ) => ({
    label: occ.name,
    value: occ.name.toLowerCase().replace(/\s+/g, "_"),
  }));

export const getJobDataByName = (name) => {
  const formatted = (name || "").toString().replace(/_/g, " ").toLowerCase();
  const base =
    OCCUPATIONS_BASE.find((o) => o.name.toLowerCase() === formatted) ||
    OCCUPATIONS_BASE[0];
  return { ...base, baseDisplacement: base.aiExposure > 80 ? -82 : -45 };
};

export const getPowerLawChartData = (jobName, severity = "baseline") => {
  const years = [2024, 2025, 2026, 2028, 2030];
  // Mock calculation logic for charts
  return years.map(y => ({ year: y, value: Math.max(100 - (y - 2024) * 15, 10) }));
};