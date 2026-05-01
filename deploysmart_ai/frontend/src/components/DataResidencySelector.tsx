import React, { useState } from "react";
import { Select, useToast } from "@chakra-ui/react";
import { useTranslation } from "react-i18next";

const RESIDENCY_OPTIONS = [
  { value: "us", label: "US East" },
  { value: "eu", label: "EU Central" },
  { value: "asia", label: "Asia Pacific" },
];

/**
 * Component to allow users to select their data residency region.
 * Exported as a default export to resolve Header.tsx error.
 */
const DataResidencySelector: React.FC = () => {
  const { t } = useTranslation('common');
  const toast = useToast();
  const [selectedRegion, setSelectedRegion] = useState(() => {
    if (typeof window !== "undefined") {
      return localStorage.getItem("data_residency_region") || "us";
    }
    return "us";
  });

  const handleRegionChange = (event: React.ChangeEvent<HTMLSelectElement>) => {
    const newRegion = event.target.value;
    setSelectedRegion(newRegion);
    if (typeof window !== "undefined") {
      localStorage.setItem("data_residency_region", newRegion);
    }

    toast({
      title: t("dataResidency.changeSuccess"),
      description: t("dataResidency.changeMessage").replace(
        "{region}",
        newRegion,
      ),
      status: "info",
      duration: 3000,
      isClosable: true,
    });

    // Placeholder for actual global state update/API call
    console.log(`Data residency switched to: ${newRegion}`);
  };

  return (
    <Select
      value={selectedRegion}
      onChange={handleRegionChange}
      size="sm"
      width="150px"
      bg="gray.50"
      data-testid="data-residency-selector"
    >
      {RESIDENCY_OPTIONS.map((option) => (
        <option key={option.value} value={option.value}>
          {option.label}
        </option>
      ))}
    </Select>
  );
};

export default DataResidencySelector;
