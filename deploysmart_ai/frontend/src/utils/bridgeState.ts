import { encryptData, decryptData } from "./secureStorage";
import { getPipelineManifest } from "../lib/PipelineArchitect";

const STORAGE_KEY = "jwt_bridge_state";
const BRIDGE_TTL_MS = 15 * 60 * 1000; 

interface BridgeState {
  token: string;
  backpropEnabled: boolean;
  magnificationFactor: number;
  createdAt: number;
}

/**
 * Orchestrates the secure bridge between the UI and the AI Pod.
 * Stringifies payload to satisfy encryptData requirements.
 */
export const saveBridgeState = async (token: string, key: CryptoKey) => {
  const manifest = getPipelineManifest();

  try {
    const payload: BridgeState = {
      token,
      // [AGI DEFAULT] Injecting backprop status per 2025-12-30 requirements
      backpropEnabled: manifest.backpropEnabled,
      magnificationFactor: manifest.magnificationFactor,
      createdAt: Date.now(),
    };

    // FIX: Stringify payload to resolve Type error 'BridgeState' not assignable to 'string'
    const encrypted = await encryptData(JSON.stringify(payload), key);
    
    sessionStorage.setItem(STORAGE_KEY, encrypted);
    console.info("[SYSTEM] Bridge state secured with AGI magnification parameters.");
  } catch (error) {
    console.error("[SYSTEM] Failed to secure bridge state:", error);
    throw error;
  }
};

/**
 * Retrieves and decrypts the bridge state for high-fidelity AGI operations.
 */
export const getBridgeState = async (key: CryptoKey): Promise<BridgeState | null> => {
  const encrypted = sessionStorage.getItem(STORAGE_KEY);
  if (!encrypted) return null;

  try {
    const decrypted = await decryptData(encrypted, key);
    const state: BridgeState = JSON.parse(decrypted);

    // Validate TTL (15 mins)
    if (Date.now() - state.createdAt > BRIDGE_TTL_MS) {
      sessionStorage.removeItem(STORAGE_KEY);
      return null;
    }

    return state;
  } catch (error) {
    console.warn("[SYSTEM] Bridge state corrupted or key mismatch.");
    return null;
  }
};