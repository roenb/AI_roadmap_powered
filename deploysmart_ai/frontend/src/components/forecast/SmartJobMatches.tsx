import React from "react";
import {
  Box,
  VStack,
  Heading,
  HStack,
  Text,
  Badge,
  Progress,
} from "@chakra-ui/react";

export const SmartJobMatches = ({
  signals,
}: {
  signals: Record<number, number>;
}) => {
  const avg =
    Object.values(signals).length > 0
      ? Object.values(signals).reduce((a, b) => a + b, 0) /
        Object.values(signals).length
      : 3;
  const matches = [
    { r: "AI Orchestrator", m: 92 + avg / 2 },
    { r: "Process Architect", m: 78 + avg / 3 },
    { r: "Neural Curator", m: 65 + avg / 4 },
  ];
  return (
    <Box
      p={12}
      bg="rgba(255,255,255,0.03)"
      borderRadius="4xl"
      border="2px solid"
      borderColor="#4A90E2"
      boxShadow="2xl"
      w="full"
    >
      <Heading size="xs" color="#4A90E2" mb={8} letterSpacing="widest">
        TOP MATCHED SMART JOBS
      </Heading>
      <VStack align="stretch" spacing={8}>
        {matches.map((j) => (
          <Box key={j.r}>
            <HStack justify="space-between">
              <Text fontWeight="bold">{j.r}</Text>
              <Badge colorScheme="blue">{j.m.toFixed(0)}%</Badge>
            </HStack>
            <Progress
              value={j.m}
              size="sm"
              mt={2}
              colorScheme="blue"
              borderRadius="full"
            />
          </Box>
        ))}
      </VStack>
    </Box>
  );
};
