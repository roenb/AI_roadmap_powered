import { Logger } from "../utils/logger";

/**
 * Lead generation handler for enterprise readiness requests.
 * Emphasizes security, data ownership, and professional context.
 */
export const handleLeadCapture = async (req: any, res: any) => {
  const { email, company, posture, sessionId } = req.body;

  if (!email || !email.includes("@")) {
    return res
      .status(400)
      .json({ error: "Valid professional email required." });
  }

  try {
    // In a production environment, this would integrate with a CRM (e.g., Salesforce/HubSpot)
    Logger.info("Enterprise Lead Captured", {
      email,
      company,
      posture,
      sessionId,
      source: "forecast_final_attractor",
      service_requested: "ai_readiness_snapshot",
    });

    return res.status(200).json({
      message: "Success",
      detail: "Your readiness report request has been queued for analysis.",
    });
  } catch (error) {
    Logger.error("Lead Capture Failure", { error });
    return res.status(500).json({ error: "Internal processing error." });
  }
};
