export const updateLocalPipelineField = (pipelineId, field, value) => {
  if (!pipelineId || !field) return;
  const key = `pipeline_${pipelineId}`;
  const existing = JSON.parse(localStorage.getItem(key) || "{}");
  existing[field] = value;
  localStorage.setItem(key, JSON.stringify(existing));
};

export const getLocalPipelineData = (pipelineId) => {
  if (!pipelineId) return {};
  const key = `pipeline_${pipelineId}`;
  return JSON.parse(localStorage.getItem(key) || "{}");
};
