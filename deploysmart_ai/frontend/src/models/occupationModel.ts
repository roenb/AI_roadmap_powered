export interface OccupationForecast {
  occupation: string;
  severity: "Low" | "Moderate" | "Drastic";
  trend: "up" | "down" | "flat";
  sample_size: number;
  chart: any; // Placeholder for chart data structure
  timeline: { time: string; avgRisk: number; avgUsage: number }[];
  // Add other necessary fields as needed by your components
}
