import React, { useState } from "react";
// Placeholder component for CareerPathSimulator
const CareerPathSimulator = ({
  forecast,
  onSelectStrategy,
}: {
  forecast: any;
  onSelectStrategy: (strategy: string) => void;
}) => {
  const [strategy, setStrategy] = useState("adapt");

  const handleClick = (s: string) => {
    setStrategy(s);
    onSelectStrategy(s);
  };

  return (
    <div
      style={{
        padding: "20px",
        margin: "20px 0",
        background: "#333",
        color: "white",
        borderRadius: "10px",
      }}
    >
      <h3>Career Path Simulator Placeholder</h3>
      <p>Current Strategy: {strategy}</p>
      <button onClick={() => handleClick("reskill")}>Select Reskill</button>
    </div>
  );
};
export default CareerPathSimulator;
