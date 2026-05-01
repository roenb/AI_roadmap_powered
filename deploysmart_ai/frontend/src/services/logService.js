import { apiClient } from "../utils/apiClient";
// Changed to default import
import DEFAULT_SYSTEM_CONFIG from "../../config/system_config.json";

const getLogServiceConfig = () => {
  let config = DEFAULT_SYSTEM_CONFIG.logService || {};
  if (typeof window !== "undefined") {
    const storedBaseConfig = localStorage.getItem("smart_config_base");
    if (storedBaseConfig) {
      try {
        const parsedStored = JSON.parse(storedBaseConfig);
        if (parsedStored.logService) {
          config = { ...config, ...parsedStored.logService };
        }
      } catch (e) {
        console.warn(
          "logService: Could not parse stored base configurations for log service, using defaults.",
          e,
        );
      }
    }
  }
  // These paths are relative to the domain root for the webhook endpoints, not the /api base
  config.apiBaseUrl = config.apiBaseUrl || "/smarttasks/wh";
  config.logsEndpoint = config.logsEndpoint || "/logs";
  config.defaultQueryLimit = Number(config.defaultQueryLimit) || 25;
  return config;
};

const getRootApiBaseUrl = (authServer) => {
  if (authServer === "cloud")
    return DEFAULT_SYSTEM_CONFIG.oauthCloud?.api_base_url;
  if (authServer === "de") return DEFAULT_SYSTEM_CONFIG.oauthDE?.api_base_url;
  if (authServer === "local")
    return DEFAULT_SYSTEM_CONFIG.oauthLocal?.api_base_url;
  return "";
};

// --- MOCKED FUNCTIONS (Removed API Calls) ---

// The handleApiResponse utility is now redundant since no actual API calls are made here.
// I've removed it and embedded mock logic into the public functions.

export const fetchPipelineRunEvents = async (uniqiId, authServer) => {
  if (!uniqiId) {
    console.error(
      "[LogService Mock] Unique ID (uniqiId) is required to fetch log event.",
    );
    throw new Error("Unique ID (uniqiId) is required to fetch log event.");
  }

  // Log the attempt instead of making an API call
  console.log(
    `[LogService Mock] Returning mock detail data for run ID: ${uniqiId}. Network logging is disabled.`,
  );

  // Return a mock data structure simulating a single detailed log entry for the LogViewer
  // This prevents dependent components from crashing when the API is missing.
  return {
    id: 999,
    uniqiId: uniqiId,
    rule: "Mock Rule - Instruction Pipeline",
    type: "WebHook",
    status: true, // Mocking success
    totalTimeHandle: 0.523,
    createdAt: new Date().toISOString(),
    details: {
      status: "OK",
      message: `Mock log details for run ${uniqiId}. API logging is currently disabled.`,
    },
  };
};

export const fetchRecentLogRuns = async (authServer, params = {}) => {
  const config = getLogServiceConfig();

  // Log the attempt instead of making an API call
  console.log(
    `[LogService Mock] Attempted to fetch recent log runs (limit: ${params.limit || config.defaultQueryLimit}). Returning empty array. Network logging is disabled.`,
  );

  // Return mock data structure compatible with the component expecting recent log runs/history
  return {
    data: [], // Return an empty array to indicate no history
    meta: { pagination: { total: 0 } },
  };
};
