export const FABRIC_PIPELINES = {
  ANONYMOUS_SESSION: {
    pipeline_id: 'pl_anon_tracking_v1',
    webhook: 'session-init-PLACEHOLDER',
    payload_schema: ['device_id', 'referrer', 'geo_location']
  },
  GUEST_INTENT: {
    pipeline_id: 'pl_guest_enrichment_v2',
    webhook: 'guest-intent-PLACEHOLDER',
    payload_schema: ['device_id', 'manual_role', 'manual_industry', 'simulated_entropy']
  },
  LEAD_CAPTURE: {
    pipeline_id: 'pl_lead_ingest_v4',
    webhook: 'lead-sync-PLACEHOLDER',
    payload_schema: ['email', 'linkedin_url', 'auth_token']
  },
  VECTOR_ANALYSIS: {
    pipeline_id: 'pl_vector_mining_v1',
    webhook: 'vector-process-PLACEHOLDER',
    payload_schema: ['full_profile_json', 'risk_score', 'skill_vectors']
  }
};