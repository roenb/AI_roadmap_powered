import React, { useState, useEffect } from "react";
import {
  Select,
  Box,
  HStack,
  Heading,
  useColorModeValue,
} from "@chakra-ui/react";
import { apiClient } from "../utils/apiClient";

export const ForecastHeader = ({ onJobChange, currentJobId }) => {
  const [occupations, setOccupations] = useState([]);
  const [isSyncing, setIsSyncing] = useState(false);

  useEffect(() => {
    const loadData = async () => {
      setIsSyncing(true);
      try {
        console.log(
          "[Sync] Fetching occupations from /api/v1/forecast/occupations",
        );
        const res = await apiClient.get("/forecast/occupations");
        // Extraction logic to handle axios vs fetch wrappers
        const list = res?.data || res || [];
        setOccupations(Array.isArray(list) ? list : []);
      } catch (err) {
        console.error("[Sync] Dropdown populate failed:", err);
      } finally {
        setIsSyncing(false);
      }
    };
    loadData();
  }, []);

  return (
    <HStack spacing={4} p={4} bg="rgba(15,15,30,0.9)" borderRadius="md">
      <Heading size="md" color="white">
        Trajectory:
      </Heading>
      <Select
        value={currentJobId}
        onChange={(e) => onJobChange(e.target.value)}
        placeholder={isSyncing ? "Syncing Data..." : "Select Role"}
        bg="#E3F2FD"
        color="gray.800"
        width="280px"
      >
        {occupations.map((occ) => (
          <option
            key={occ.id}
            value={occ.id}
            style={{ background: "#0F0F1E", color: "white" }}
          >
            {occ.name}
          </option>
        ))}
      </Select>
    </HStack>
  );
};
