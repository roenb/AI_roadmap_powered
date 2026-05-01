/**
 * B2B Team Dashboard.
 * Displays aggregated smart-job readiness for organizations with 3+ participants.
 * Defensive implementation to prevent build-time crashes during static generation.
 */
import React from "react";
import {
  Box,
  Heading,
  SimpleGrid,
  Stat,
  StatLabel,
  StatNumber,
  Card,
  CardBody,
  Text,
  VStack,
  Center,
  Spinner,
} from "@chakra-ui/react";

interface OrgDashboardProps {
  orgData?: {
    domain: string;
    headcount: number;
    avgReadiness: number;
    roleDistribution: string[];
    isTeamViewUnlocked: boolean;
  };
}

const OrgDashboardPage: React.FC<OrgDashboardProps> = ({ orgData }) => {
  // 1. Build-time / Prerender Defense: If no data is passed, show a loading/empty state
  // This prevents the 'Cannot read properties of undefined (reading "domain")' error
  if (!orgData) {
    return (
      <Center h="100vh" p={8}>
        <VStack spacing={4}>
          <Spinner size="xl" color="brand.500" />
          <Text fontSize="lg" fontWeight="bold">
            Preparing Team Insights...
          </Text>
          <Text color="gray.500">
            If this screen persists, ensure your organization has at least 3
            active participants.
          </Text>
        </VStack>
      </Center>
    );
  }

  return (
    <Box p={8} maxW="7xl" mx="auto">
      <VStack align="start" spacing={6} mb={10}>
        <Heading size="2xl">Team Forecast: {orgData.domain}</Heading>
        <Stat color="gray.600">
          Aggregated insights based on {orgData.headcount} team members.
        </Stat>
      </VStack>

      <SimpleGrid columns={{ base: 1, md: 3 }} spacing={10} mb={10}>
        <Card variant="outline" borderRadius="xl" boxShadow="sm">
          <CardBody>
            <Stat>
              <StatLabel fontWeight="bold" fontSize="sm" color="gray.500">
                Team AI Readiness
              </StatLabel>
              <StatNumber fontSize="3xl" color="brand.500">
                {orgData.avgReadiness.toFixed(1)}%
              </StatNumber>
            </Stat>
          </CardBody>
        </Card>
      </SimpleGrid>

      <Heading size="lg" mb={4}>
        Smart Job Distribution
      </Heading>
      <Box
        bg="gray.50"
        p={6}
        borderRadius="2xl"
        border="1px solid"
        borderColor="gray.100"
      >
        {orgData.roleDistribution && orgData.roleDistribution.length > 0 ? (
          orgData.roleDistribution.map((role: string, idx: number) => (
            <Text key={idx} py={1} fontSize="md">
              • {role}
            </Text>
          ))
        ) : (
          <Text fontStyle="italic" color="gray.400">
            No roles analyzed yet.
          </Text>
        )}
      </Box>
    </Box>
  );
};

export default OrgDashboardPage;
