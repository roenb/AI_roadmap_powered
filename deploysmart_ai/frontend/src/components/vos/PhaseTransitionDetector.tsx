import React, { useEffect, useState } from "react";
import { Box, Text, useToast } from "@chakra-ui/react";
import { keyframes } from '@emotion/react'; // ✅ FIXED HERE

const pulse = keyframes`
  0% { opacity: 0.4; }
  50% { opacity: 1; }
  100% { opacity: 0.4; }
`;

/**
 * PhaseTransitionDetector: Implements deploysmart_ai Layer 3.5 logic.
 * Monitors system 'pressure' to detect regime shifts in agent behavior.
 */
export const PhaseTransitionDetector: React.FC<{ pressure: number }> = ({ pressure }) => {
  const [regime, setRegime] = useState("STABLE");
  const toast = useToast();

  useEffect(() => {
    if (pressure > 0.8 && regime !== "CRITICAL") {
      setRegime("CRITICAL");
      toast({
        title: "⚠️ Phase Transition Detected",
        description: "System entering Layer 3.5 High-Friction Mode.",
        status: "warning",
        duration: 5000,
      });
    } else if (pressure <= 0.8 && regime !== "STABLE") {
      setRegime("STABLE");
    }
  }, [pressure, regime, toast]);

  return (
    <Box
      p={2}
      borderRadius="md"
      bg={regime === "CRITICAL" ? "orange.900" : "transparent"}
    >
      <Text
        fontSize="xs"
        color={regime === "CRITICAL" ? "orange.200" : "gray.500"}
        animation={regime === "CRITICAL" ? `${pulse} 2s infinite` : "none"}
      >
        REGIME: {regime}
      </Text>
    </Box>
  );
};
