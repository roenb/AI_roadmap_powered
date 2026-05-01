export class GatewayClient {
  private baseUrl: string;

  constructor() {
    this.baseUrl = process.env.NEXT_PUBLIC_GATEWAY_URL || "";
  }

  private async request(path: string, body: any) {
    const res = await fetch(`${this.baseUrl}${path}`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      credentials: "include",
      body: JSON.stringify(body),
    });

    if (!res.ok) {
      throw new Error(`Gateway request failed: ${path}`);
    }

    return res.json();
  }

  persistPersona(snapshot: any) {
    return this.request("/api/forecast", snapshot);
  }

  startAIPodSession(payload: any) {
    return this.request("/api/session/start", payload);
  }

  completeAIPodSession(payload: any) {
    return this.request("/api/session/complete", payload);
  }
}
