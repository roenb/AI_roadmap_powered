import React from "react";
import {
  Box,
  VStack,
  Circle,
  Text,
  Tooltip,
  useColorModeValue,
} from "@chakra-ui/react";
import { useJourneyState } from "../../state/useJourneyState";

/**
 * SideJourneyTimeline acts as a vertical progress indicator and narrative attractor.
 * Ends with the "Future AI Job" node to pull the user through the experience.
 */
export const SideJourneyTimeline: React.FC = () => {
  const { scrollDepth, posture } = useJourneyState();
  const activeColor = "brand.blue";
  const inactiveColor = useColorModeValue("gray.200", "gray.700");

  const milestones = [
    { id: "start", label: "The Present" },
    { id: "today", label: "Immediate Impact" },
    { id: "horizon", label: "2-5 Year Shift" },
    { id: "attractor", label: "Your Future AI Job", isAttractor: true },
  ];

  return (
    <Box
      position="fixed"
      right="8"
      top="50%"
      transform="translateY(-50%)"
      zIndex="900"
      display={{ base: "none", lg: "block" }}
    >
      <VStack spacing="4" align="center" position="relative">
        <Box
          position="absolute"
          top="0"
          bottom="0"
          w="2px"
          bg={inactiveColor}
          zIndex="-1"
        />
        {milestones.map((m, idx) => {
          const isPast = scrollDepth > (idx / (milestones.length - 1)) * 0.8;
          return (
            <Tooltip key={m.id} label={m.label} placement="left" hasArrow>
              <Circle
                size={m.isAttractor ? "12px" : "8px"}
                bg={isPast ? activeColor : inactiveColor}
                boxShadow={
                  m.isAttractor && !isPast
                    ? "0 0 10px var(--chakra-colors-brand-pink)"
                    : "none"
                }
                transition="all 0.3s ease"
                cursor="pointer"
                _hover={{ transform: "scale(1.2)" }}
              />
            </Tooltip>
          );
        })}
      </VStack>
    </Box>
  );
};
