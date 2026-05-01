// deploysmart_ai_web_src/src/logger.ts
// Removed winston completely, implementing console logging for frontend compatibility

export const logger = {
  info: (...args) => console.log("[Logger] INFO:", ...args),
  warn: (...args) => console.warn("[Logger] WARN:", ...args),
  error: (...args) => console.error("[Logger] ERROR:", ...args),
};
