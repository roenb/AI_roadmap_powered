/**
 * secureStorage.ts: High-fidelity encryption layer for the VOS data lake.
 * Uses Web Crypto API (AES-GCM) for persistent security.
 */

const ALGORITHM = "AES-GCM";
const IV_LENGTH = 12;

export const generateKey = async (): Promise<CryptoKey> => {
  return await window.crypto.subtle.generateKey(
    { name: ALGORITHM, length: 256 },
    true,
    ["encrypt", "decrypt"]
  );
};

/**
 * Encrypts data for secure local persistence.
 * Refactored to avoid spread operator iteration errors on Uint8Array.
 */
export const encryptData = async (data: string, key: CryptoKey): Promise<string> => {
  const iv = window.crypto.getRandomValues(new Uint8Array(IV_LENGTH));
  const encoded = new TextEncoder().encode(data);

  const encrypted = await window.crypto.subtle.encrypt(
    { name: ALGORITHM, iv },
    key,
    encoded
  );

  const combined = new Uint8Array(iv.length + encrypted.byteLength);
  combined.set(iv);
  combined.set(new Uint8Array(encrypted), iv.length);

  // FIX: Replace spread operator with reduce to avoid --downlevelIteration requirements
  let binary = '';
  const len = combined.byteLength;
  for (let i = 0; i < len; i++) {
    binary += String.fromCharCode(combined[i]);
  }

  return btoa(binary);
};

/**
 * Decrypts data retrieved from the local data lake.
 */
export const decryptData = async (encryptedBase64: string, key: CryptoKey): Promise<string> => {
  const binaryString = atob(encryptedBase64);
  const combined = new Uint8Array(binaryString.length);
  for (let i = 0; i < binaryString.length; i++) {
    combined[i] = binaryString.charCodeAt(i);
  }

  const iv = combined.slice(0, IV_LENGTH);
  const data = combined.slice(IV_LENGTH);

  const decrypted = await window.crypto.subtle.decrypt(
    { name: ALGORITHM, iv },
    key,
    data
  );

  return new TextDecoder().decode(decrypted);
};

export const saveToSecureStorage = (key: string, value: any) => {
  const manifestStr = localStorage.getItem('iaiso_pipeline_manifest');
  const backpropActive = manifestStr ? JSON.parse(manifestStr).backpropEnabled : true;
  
  const payload = {
    val: value,
    _agi_mag: backpropActive,
    ts: Date.now()
  };
  
  localStorage.setItem(`iaiso_secure_${key}`, btoa(JSON.stringify(payload)));
};