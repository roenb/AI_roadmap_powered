import React, { useEffect } from "react";
import { Box, Heading, Text, Badge, VStack } from "@chakra-ui/react";
// [FIX] Updated import to use standard '@/' alias defined in tsconfig
import { useProjectAutomation } from "@/hooks/useProjectAutomation";

export default function DashboardComponent() {
  const { logEvent } = useProjectAutomation();

  useEffect(() => {
    logEvent("Dashboard Mounted");
  }, [logEvent]);

  return (
    <Box p={6} bg="whiteAlpha.50" borderRadius="xl" border="1px solid" borderColor="whiteAlpha.200">
      <VStack align="start" spacing={4}>
        <Badge colorScheme="green">SYSTEM ONLINE</Badge>
        <Heading size="md" color="white">Project Automation Dashboard</Heading>
        <Text color="gray.400">
          Real-time metrics and automation triggers will appear here.
        </Text>
      </VStack>
    </Box>
  );
}