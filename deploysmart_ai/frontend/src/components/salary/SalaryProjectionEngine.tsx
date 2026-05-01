import React from "react";
// Placeholder component for SalaryProjectionEngine
const SalaryProjectionEngine = ({
  forecast,
  strategy,
}: {
  forecast: any;
  strategy: string;
}) => (
  <div
    style={{
      padding: "20px",
      margin: "20px 0",
      background: "#444",
      color: "white",
      borderRadius: "10px",
    }}
  >
    <h3>Salary Projection Engine Placeholder</h3>
    <p>Strategy input: {strategy}</p>
  </div>
);
export default SalaryProjectionEngine;
