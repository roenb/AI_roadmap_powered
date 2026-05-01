/**
 * Simple client-side logger utility.
 * This ensures the logger module is resolvable.
 */

const log = (level, message, ...args) => {
  if (typeof window !== "undefined") {
    const timestamp = new Date().toISOString();
    const logMessage = `[${timestamp}] [${level.toUpperCase()}] ${message}`;

    // In a production app, this would also send data to a remote logging service.

    switch (level) {
      case "error":
        console.error(logMessage, ...args);
        break;
      case "warn":
        console.warn(logMessage, ...args);
        break;
      case "info":
        console.info(logMessage, ...args);
        break;
      case "debug":
      default:
        // Only log debug/default messages in development environment
        if (process.env.NODE_ENV !== "production") {
          console.log(logMessage, ...args);
        }
        break;
    }
  }
};

export const logger = {
  error: (message, ...args) => log("error", message, ...args),
  warn: (message, ...args) => log("warn", message, ...args),
  info: (message, ...args) => log("info", message, ...args),
  debug: (message, ...args) => log("debug", message, ...args),
  log: (message, ...args) => log("info", message, ...args),
};

export default logger;
