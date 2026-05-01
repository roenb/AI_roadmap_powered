// src/components/ProjectDropdown.jsx (patched)
import React from "react";
import { Select } from "@chakra-ui/react";
import PropTypes from "prop-types";

const ProjectDropdown = ({ projects, selectedProjectId, onProjectSelect }) => {
  const handleChange = (event) => {
    const projectId = event.target.value;
    if (onProjectSelect) onProjectSelect(projectId);
  };

  return (
    <Select
      placeholder="Select project"
      value={selectedProjectId || ""}
      onChange={handleChange}
    >
      {projects.map((project) => (
        <option key={project.id} value={project.id}>
          {project.name}
        </option>
      ))}
    </Select>
  );
};

ProjectDropdown.propTypes = {
  projects: PropTypes.array.isRequired,
  selectedProjectId: PropTypes.string,
  onProjectSelect: PropTypes.func,
};

export default ProjectDropdown;
