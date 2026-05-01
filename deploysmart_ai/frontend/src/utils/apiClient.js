import axios from "axios";

/**
 * Public deploysmart_ai API Client.
 * Corrected to export both 'apiClient' and default to satisfy existing curly-brace imports.
 */
export const apiClient = axios.create({
  baseURL: process.env.NEXT_PUBLIC_APP_BASE_URL || "http://localhost:8000",
  headers: {
    "Content-Type": "application/json",
    "X-deploysmart_ai-Ingestion-Engine": "VOS-Public-Storyteller"
  },
  timeout: 15000
});

apiClient.interceptors.request.use((config) => {
  console.log(`[VOS-FETCH] Ingesting: ${config.url}`);
  return config;
});

export default apiClient;