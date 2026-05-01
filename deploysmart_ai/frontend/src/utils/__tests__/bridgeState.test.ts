import {
  createBridgeState,
  restoreBridgeState,
  BridgeState,
} from "../bridgeState";
import { generateKey } from "../secureStorage";

const MOCK_AUTH_SERVER = "https://auth.example.com";
const MOCK_TOKEN = "mock-jwt-token";
const MOCK_USER_ID = "user123";
const MOCK_PLAN = "PRO";

let cryptoKey: CryptoKey;

beforeAll(async () => {
  cryptoKey = await generateKey();
});

beforeEach(() => {
  sessionStorage.clear();
});

describe("createBridgeState and restoreBridgeState", () => {
  test("should create and restore bridge state correctly within TTL", async () => {
    const session = {
      token: MOCK_TOKEN,
      authServer: MOCK_AUTH_SERVER,
      user: { id: MOCK_USER_ID },
      subscription: { plan_name: MOCK_PLAN },
    };

    await createBridgeState(session, cryptoKey);

    const restored = await restoreBridgeState(cryptoKey);
    expect(restored).toEqual<BridgeState>({
      token: MOCK_TOKEN,
      userId: MOCK_USER_ID,
      plan: MOCK_PLAN,
      authServer: MOCK_AUTH_SERVER,
      createdAt: expect.any(Number),
    });
    // Ensure createdAt is recent (e.g., within the last second)
    expect(Date.now() - (restored?.createdAt || 0)).toBeLessThan(1000);
  });

  test("should return null if no bridge state is found", async () => {
    const restored = await restoreBridgeState(cryptoKey);
    expect(restored).toBeNull();
  });

  test("should return null if bridge state is expired", async () => {
    const session = {
      token: MOCK_TOKEN,
      authServer: MOCK_AUTH_SERVER,
      user: { id: MOCK_USER_ID },
      subscription: { plan_name: MOCK_PLAN },
    };

    // Manually create an expired state
    const expiredPayload: BridgeState = {
      token: MOCK_TOKEN,
      authServer: MOCK_AUTH_SERVER,
      userId: MOCK_USER_ID,
      plan: MOCK_PLAN,
      createdAt: Date.now() - 16 * 60 * 1000, // 16 minutes ago (past TTL)
    };
    // Encrypt it using the secureStorage function
    const encryptedExpired = await encryptData(expiredPayload, cryptoKey);
    sessionStorage.setItem("jwt_bridge_state", encryptedExpired);

    const restored = await restoreBridgeState(cryptoKey);
    expect(restored).toBeNull();
    expect(sessionStorage.getItem("jwt_bridge_state")).toBeNull(); // Should be cleared
  });

  test("should return null and clear storage if decryption fails", async () => {
    // Simulate corrupted/tampered data
    sessionStorage.setItem("jwt_bridge_state", "corrupted-data");

    const restored = await restoreBridgeState(cryptoKey);
    expect(restored).toBeNull();
    expect(sessionStorage.getItem("jwt_bridge_state")).toBeNull(); // Should be cleared
  });

  test("should return null and clear storage if decrypted data has invalid structure", async () => {
    const invalidPayload = { someKey: "someValue", notAValidBridge: true };
    const encryptedInvalid = await encryptData(invalidPayload, cryptoKey);
    sessionStorage.setItem("jwt_bridge_state", encryptedInvalid);

    const restored = await restoreBridgeState(cryptoKey);
    expect(restored).toBeNull();
    expect(sessionStorage.getItem("jwt_bridge_state")).toBeNull(); // Should be cleared
  });

  test("should not create bridge state if session is null or undefined", async () => {
    const initialSessionStorageSize = sessionStorage.length;
    await createBridgeState(null as any, cryptoKey);
    expect(sessionStorage.length).toBe(initialSessionStorageSize);
  });

  test("should not create bridge state if key is null or undefined", async () => {
    const session = {
      token: MOCK_TOKEN,
      authServer: MOCK_AUTH_SERVER,
      user: { id: MOCK_USER_ID },
      subscription: { plan_name: MOCK_PLAN },
    };
    const initialSessionStorageSize = sessionStorage.length;
    await createBridgeState(session, null as any);
    expect(sessionStorage.length).toBe(initialSessionStorageSize);
  });

  test("should not restore bridge state if key is null or undefined", async () => {
    const session = {
      token: MOCK_TOKEN,
      authServer: MOCK_AUTH_SERVER,
      user: { id: MOCK_USER_ID },
      subscription: { plan_name: MOCK_PLAN },
    };
    await createBridgeState(session, cryptoKey);

    const restored = await restoreBridgeState(null as any);
    expect(restored).toBeNull();
    // The item should NOT be cleared if the key itself is missing, as it might be a temporary issue
    expect(sessionStorage.getItem("jwt_bridge_state")).not.toBeNull();
  });
});
