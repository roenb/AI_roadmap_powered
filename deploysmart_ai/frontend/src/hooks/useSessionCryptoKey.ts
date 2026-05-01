import { useState, useEffect } from "react";
import { generateKey } from "../utils/secureStorage";

export const useSessionCryptoKey = () => {
  const [key, setKey] = useState<CryptoKey | null>(null);

  useEffect(() => {
    // Generate a new session key only once when the component mounts
    generateKey().then(setKey);
  }, []);

  return key;
};
