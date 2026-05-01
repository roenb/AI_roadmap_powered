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

ChartJS.register(
  RadialLinearScale,
  PointElement,
  LineElement,
  Filler,
  Tooltip,
  Legend,
);

interface VisualizationProps {
  type: string;
  data: {
    infraLevel: number;
    teamLevel: number;
    dataQualityLevel: number;
    biasMitigationLevel: number;
  };
  company: string;
}

const isValidData = (data: VisualizationProps["data"]): boolean => {
  return (
    typeof data === "object" &&
    data !== null &&
    [
      data.infraLevel,
      data.teamLevel,
      data.dataQualityLevel,
      data.biasMitigationLevel,
    ].every((value) => typeof value === "number" && value >= 1 && value <= 5)
  );
};

const Visualization: React.FC<VisualizationProps> = ({
  type,
  data,
  company,
}) => {
  if (type !== "maturity") {
    return (
      <div role="alert" aria-label="Error: Unsupported visualization type">
        Unsupported visualization type
      </div>
    );
  }

  if (!isValidData(data)) {
    return (
      <div role="alert" aria-label="Error: Invalid data for visualization">
        Invalid or incomplete data for visualization
      </div>
    );
  }

  const chartData = {
    labels: ["Infraestructura", "Equipo", "Datos", "Ética"],
    datasets: [
      {
        label: company,
        data: [
          data.infraLevel,
          data.teamLevel,
          data.dataQualityLevel,
          data.biasMitigationLevel,
        ],
        backgroundColor: "rgba(75, 192, 192, 0.2)",
        borderColor: "rgba(75, 192, 192, 1)",
        borderWidth: 1,
      },
    ],
  };

  const options = {
    plugins: { legend: { position: "top" as const } },
    scales: { r: { max: 5, min: 1, ticks: { stepSize: 1 } } },
  };

  return (
    <div role="img" aria-label="Radar chart of AI readiness maturity levels">
      <Radar data={chartData} options={options} />
    </div>
  );
};

export default Visualization;
