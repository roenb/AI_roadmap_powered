import logger from "./logger";

export async function refreshToken(): Promise<string> {
  try {
    const response = await fetch("/api/refresh", { method: "POST" });
    if (!response.ok) {
      const error = await response.json();
      logger.error("Token refresh failed", { status: response.status, error });
      throw new Error("Refresh failed");
    }
    const { token } = await response.json();
    logger.info("Token refreshed successfully");
    return token;
  } catch (e) {
    logger.error("Network error during refresh", { error: e });
    throw e;
  }
}
