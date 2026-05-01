import React, { useMemo } from "react";
import { Select } from "@chakra-ui/react";
import { useTranslation } from "react-i18next";

/**
 * Enterprise Language Selector with Geometric Safety.
 * Fixed to prevent 'split' error on undefined i18n.language during hydration.
 */
export const LanguageSelect = () => {
  const { i18n } = useTranslation('common');
  const bgColor = "#E3F2FD"; // Light Blue UI Policy
  const textColor = "gray.800";

  // FIX: Multi-layer safety guard for asynchronous i18n initialization
  const currentLang = useMemo(() => {
    if (!i18n || typeof i18n.language !== "string") return "en";
    try {
      return i18n.language.split("-")[0] || "en";
    } catch (err) {
      return "en";
    }
  }, [i18n?.language]);

  const handleChange = (e) => {
    const newLang = e.target.value;
    if (i18n?.changeLanguage) {
      i18n.changeLanguage(newLang);
      if (typeof window !== "undefined") {
        localStorage.setItem("i18nextLng", newLang);
      }
    }
  };

  return (
    <Select
      width="160px"
      size="sm"
      variant="filled"
      bg={bgColor}
      color={textColor}
      _hover={{ bg: "#BBDEFB" }}
      _focus={{ bg: bgColor, borderColor: "purple.400" }}
      value={currentLang}
      onChange={handleChange}
      borderRadius="md"
      cursor="pointer"
    >
      <option value="en">English</option>
      <option value="vi">Tiếng Việt</option>
      <option value="de">Deutsch</option>
      <option value="fr">Français</option>
      <option value="es">Español</option>
    </Select>
  );
};

export default LanguageSelect;
