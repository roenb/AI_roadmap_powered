import React from "react";

interface EthicsReportProps {
  score: number;
  recommendations: string[];
}

const EthicsReport: React.FC<EthicsReportProps> = ({
  score,
  recommendations,
}) => (
  <section aria-label="Ethics Assessment Report">
    <h2>Informe de Ética</h2>
    <p>Puntuación de Ética: {score}/5</p>
    <h3>Recomendaciones</h3>
    <ul>
      {recommendations.map((rec, index) => (
        <li key={index}>{rec}</li>
      ))}
    </ul>
  </section>
);

export default EthicsReport;
