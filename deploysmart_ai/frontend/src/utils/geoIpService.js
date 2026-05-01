import { useState, useEffect } from "react";

const GEO_IP_URL = "https://ipapi.co/json/";

// List of EEA countries + Switzerland where LinkedIn DMA Portability API applies
const EEA_COUNTRIES = [
  "AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL", "PT", "RO", "SK", "SI", "ES", "SE", // EU
  "NO", "IS", "LI", // EEA
  "CH" // Switzerland
];

/**
 * Fetches the user's country code.
 */
export const fetchGeoCountry = async () => {
  if (typeof window === "undefined") return "US";
  try {
    const response = await fetch(GEO_IP_URL, { method: "GET", cache: "no-cache" });
    const data = await response.json();
    return data.country_code ? data.country_code.toUpperCase() : "US";
  } catch (error) {
    console.error("Error during Geo-IP lookup:", error);
    return "US";
  }
};

/**
 * Checks if the user is in a jurisdiction that supports the LinkedIn Portability API.
 */
export const isPortabilityRegion = async () => {
  const country = await fetchGeoCountry();
  return EEA_COUNTRIES.includes(country);
};

export const useGeoCountry = () => {
  const [country, setCountry] = useState("US");
  const [isEU, setIsEU] = useState(false);

  useEffect(() => {
    let isMounted = true;
    fetchGeoCountry().then((code) => {
      if (isMounted) {
          setCountry(code);
          setIsEU(EEA_COUNTRIES.includes(code));
      }
    });
    return () => { isMounted = false; };
  }, []);

  return { country, isEU };
};