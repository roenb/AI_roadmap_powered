import React from "react";

interface RoadmapTableProps {
  phases: { name: string; milestone: string; timeline: string }[];
  roi: { value: string }[];
}

const RoadmapTable: React.FC<RoadmapTableProps> = ({ phases, roi }) => (
  <table role="grid" aria-label="AI Implementation Roadmap">
    <thead>
      <tr>
        <th>Fase</th>
        <th>Milestone</th>
        <th>Timeline</th>
        <th>ROI Estimado</th>
      </tr>
    </thead>
    <tbody>
      {phases.map((phase, index) => (
        <tr key={index}>
          <td>{phase.name}</td>
          <td>{phase.milestone}</td>
          <td>{phase.timeline}</td>
          <td>{roi[index]?.value || "N/A"}</td>
        </tr>
      ))}
    </tbody>
  </table>
);

export default RoadmapTable;
