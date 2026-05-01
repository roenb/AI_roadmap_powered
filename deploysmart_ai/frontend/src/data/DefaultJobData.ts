export interface GrowthPoint {
  year: string;
  value: number;
}

export interface JobProfile {
  role: string;
  description: string;
  riskScore: number;
  skills: string[];
  growthData: GrowthPoint[]; // Added to resolve SimulationCockpit build error
  meta: {
    category: string;
    intensity: number;
  };
}

export const DEFAULT_JOB_PROFILES: Record<string, JobProfile> = {
  "Generic Specialist": {
    role: "Generic Specialist",
    description: "A standard professional role requiring domain expertise.",
    riskScore: 45,
    skills: ["Communication", "Problem Solving", "Data Analysis"],
    growthData: [
      { year: '2024', value: 100 },
      { year: '2025', value: 95 },
      { year: '2026', value: 85 },
      { year: '2027', value: 70 },
      { year: '2028', value: 40 }
    ],
    meta: {
      category: "General",
      intensity: 0.5
    }
  }
};

export const getJobProfile = (roleName: string): JobProfile => {
  return DEFAULT_JOB_PROFILES[roleName] || DEFAULT_JOB_PROFILES["Generic Specialist"];
};