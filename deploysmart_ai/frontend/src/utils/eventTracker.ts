/**
 * Unified Event Tracking Utility.
 * Standardizes interaction data for Mixpanel, GA4, and Internal Lead Scoring.
 */
export type TrackingEvent =
  | "survey_started"
  | "survey_completed"
  | "lottery_joined"
  | "invite_link_copied"
  | "pdf_exported";

export const trackEvent = (
  eventName: TrackingEvent,
  payload: Record<string, any> = {},
) => {
  const eventData = {
    event: eventName,
    properties: {
      ...payload,
      url: typeof window !== 'undefined' ? window.location.href : '',
      timestamp: new Date().toISOString(),
      userAgent: typeof navigator !== 'undefined' ? navigator.userAgent : 'server',
    },
  };

  // 1. Internal Logging (Lead Enrichment)
  console.log(`[Analytics] ${eventName}`, eventData);

  // 2. Dispatch to External Provider (Mock implementation)
  if (typeof window !== 'undefined' && (window as any).mixpanel) {
    (window as any).mixpanel.track(eventName, eventData.properties);
  }

  // 3. Optional: Ping gateway for server-side behavior logging
  // fetch("/api/analytics/log", {
  //   method: "POST",
  //   headers: { "Content-Type": "application/json" },
  //   body: JSON.stringify(eventData),
  // }).catch(() => {});
};
