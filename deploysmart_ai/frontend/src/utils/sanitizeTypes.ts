import { ProgressDetailType } from "../types/progress";

/**
 * Sanitizes a string value to a valid ProgressDetailType.
 * This function is used to ensure that the `type` field from a WebSocket message
 * matches one of the expected values before it is used in a component.
 * @param {string} value The string to sanitize.
 * @returns {ProgressDetailType} The sanitized type, defaulting to 'info' if the input is invalid.
 */
export const sanitizeType = (value: string): ProgressDetailType => {
  if (["error", "success", "info", "warning"].includes(value)) {
    return value as ProgressDetailType;
  }
  return "info";
};
