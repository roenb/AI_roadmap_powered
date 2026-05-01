/**
 * Visualizes 'Role Compression'—the phenomenon where AI absorbs junior/mid layers.
 * Shows timeline disruption from 2024 to 2030.
 */
import React from "react";
import {
  Box,
  VStack,
  HStack,
  Text,
  Divider,
  Badge,
  Circle,
} from "@chakra-ui/react";

export const CompressionTimeline: React.FC<{ level: string }> = ({ level }) => {
  const milestones = [
    {
      year: "2024",
      event: "AI Augmentation: 20% efficiency gains in routine tasks.",
      status: "active",
    },
    {
      year: "2026",
      event: "Entry-Level Compression: Automation of 60% of junior outputs.",
      status: level === "entry" ? "critical" : "active",
    },
    {
      year: "2028",
      event: "Management Layer Shift: AI orchestrates 40% of team logistics.",
      status: level === "mid" ? "critical" : "active",
    },
    {
      year: "2030",
      event:
        "Strategic Integration: AI and Human roles merge into hybrid archetypes.",
      status: "future",
    },
  ];

  return (
    <VStack
      align="stretch"
      spacing={0}
      p={4}
      borderLeft="2px solid"
      borderColor="gray.200"
      ml={4}
    >
      {milestones.map((m, idx) => (
        <HStack key={idx} spacing={4} pb={8} position="relative">
          <Circle
            size="12px"
            bg={m.status === "critical" ? "red.500" : "brand.500"}
            position="absolute"
            left="-7px"
          />
          <Box pl={4}>
            <HStack>
              <Text fontWeight="bold" fontSize="sm">
                {m.year}
              </Text>
              {m.status === "critical" && (
                <Badge colorScheme="red">Your Career Risk Zone</Badge>
              )}
            </HStack>
            <Text fontSize="sm" color="gray.600">
              {m.event}
            </Text>
          </Box>
        </HStack>
      ))}
    </VStack>
  );
};
