// deploysmart_ai_web_src/frontend/src/pages/api/config.js
import logger from "../../utils/logger";

// Configuration module
export const config = {
  logConfig: {
    level: "info",
    format: "json",
    transports: ["console", "file"],
  },
};

export default function handler(req, res) {
  // API route handler
  logger.info("Accessing config API route");
  res
    .status(200)
    .json({ message: "Config route", logConfig: config.logConfig });
}
