// src/components/TeaserRadarChart.tsx
import {
  Chart as ChartJS,
  RadialLinearScale,
  PointElement,
  LineElement,
  Filler,
  Tooltip,
  Legend,
} from "chart.js";
import { Radar } from "react-chartjs-2";
import React from "react";

ChartJS.register(
  RadialLinearScale,
  PointElement,
  LineElement,
  Filler,
  Tooltip,
  Legend,
);

const colorPalette: Record<string, string> = {
  general: "rgba(79, 59, 169, 0.4)", // Purple
  technology: "rgba(56, 178, 172, 0.4)", // Teal
  finance: "rgba(0, 128, 255, 0.4)", // Blue
  healthcare: "rgba(255, 0, 128, 0.4)", // Magenta
  manufacturing: "rgba(34, 197, 94, 0.4)", // Green
};

const yourOrgColor = {
  backgroundColor: "rgba(255, 215, 0, 0.4)", // Gold
  borderColor: "rgba(255, 215, 0, 1)", // Solid gold border
};

interface TeaserRadarChartProps {
  yourScore: number[];
  industryBenchmarks: { industry: string; scores: number[] }[];
}

export default function TeaserRadarChart({
  yourScore,
  industryBenchmarks,
}: TeaserRadarChartProps) {
  const datasets = [
    {
      label: "Your Org",
      data: yourScore,
      backgroundColor: yourOrgColor.backgroundColor,
      borderColor: yourOrgColor.borderColor,
      borderWidth: 2,
    },
    // FIX: Add || [] to prevent 'map is undefined' error
    ...(industryBenchmarks || []).map((entry) => ({
      label: entry.industry,
      data: entry.scores,
      backgroundColor: colorPalette[entry.industry] || "rgba(200,200,200,0.3)",
      borderColor: colorPalette[entry.industry]?.replace("0.4", "1") || "#999",
      borderWidth: 2,
    })),
  ];

  const data = {
    labels: ["Tech", "People", "Data", "Processes", "Strategy"],
    datasets,
  };

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    scales: {
      r: {
        suggestedMin: 0,
        suggestedMax: 100,
        ticks: { stepSize: 20, color: "#4A5568" },
        pointLabels: {
          font: { size: 14 },
          color: "#2D3748",
        },
        grid: { color: "#CBD5E0" },
      },
    },
    plugins: {
      legend: {
        position: "top",
        labels: {
          color: "#2D3748",
          font: { size: 12 },
        },
      },
      tooltip: {
        enabled: true,
        callbacks: {
          label: (context: any) =>
            `${context.dataset.label}: ${context.formattedValue}`,
        },
      },
    } as const,
  };

  return (
    <div
      style={{
        width: "100%",
        height: "280px",
        maxWidth: "100%",
        overflow: "hidden",
      }}
    >
      <Radar
        data={data}
        options={options}
        style={{ maxWidth: "100%", height: "280px" }} // Explicitly constrain the canvas
      />
    </div>
  );
}
