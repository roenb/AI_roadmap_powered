export interface LinkedInProfileRequest {
  profileUrl: string;
  requestedAt: string;
}

export class LinkedInEnrichment {
  request(profileUrl: string): LinkedInProfileRequest {
    return {
      profileUrl,
      requestedAt: new Date().toISOString(),
    };
  }
}
