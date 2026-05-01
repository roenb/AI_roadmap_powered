import React from "react";
import { Radar } from "react-chartjs-2";
import {
  Chart as ChartJS,
  RadialLinearScale,
  PointElement,
  LineElement,
  Filler,
  Tooltip,
  Legend,
} from "chart.js";
import { Center, Text } from "@chakra-ui/react";

// Register Chart.js components (required for React-Chartjs-2)
ChartJS.register(
  RadialLinearScale,
  PointElement,
  LineElement,
  Filler,
  Tooltip,
  Legend,
);

interface RadarChartProps {
  data: {
    labels: string[];
    datasets: {
      data: number[];
      label: string;
      backgroundColor?: string;
      borderColor?: string;
      borderWidth?: number;
    }[];
  };
}

const RadarChart: React.FC<RadarChartProps> = ({ data }) => {
  // FIX: Safety check for data structure to prevent 'map' crash
  if (!data || !Array.isArray(data.datasets) || data.datasets.length === 0) {
    return (
      <Center height="250px">
        <Text color="gray.500">No radar data available to display.</Text>
      </Center>
    );
  }

  // Define chart options (can be expanded for more customization)
  const options = {
    responsive: true,
    elements: {
      line: {
        borderWidth: 2,
      },
    },
    scales: {
      r: {
        angleLines: {
          display: false,
        },
        suggestedMin: 0,
        suggestedMax: 100,
        pointLabels: {
          font: {
            size: 14,
          },
        },
        grid: {
          color: "rgba(200, 200, 200, 0.2)",
        },
        ticks: {
          display: false, // Hide the numbers on the radial axis
        },
      },
    },
    plugins: {
      legend: {
        position: "top" as const,
      },
      tooltip: {
        callbacks: {
          label: (context: any) => {
            let label = context.dataset.label || "";
            if (label) {
              label += ": ";
            }
            if (context.parsed.r !== null) {
              label += `${context.parsed.r}%`;
            }
            return label;
          },
        },
      },
    },
  };

  return <Radar data={data} options={options} />;
};

export default RadarChart;
