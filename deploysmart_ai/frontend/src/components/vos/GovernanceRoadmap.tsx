import React from "react";
import { Box, VStack, Heading, Text, Tabs, TabList, TabPanels, Tab, TabPanel, Badge, SimpleGrid } from "@chakra-ui/react";
import { useVOS } from "./VOSEngine";

export const GovernanceRoadmap: React.FC = () => {
  const { orgSize, setOrgSize } = useVOS();
  const tiers = [
    { id: 'startup', label: 'Startup', desc: 'Focus: L0-L2 Invariants. Preventing runaway optimization in R&D stages.', color: 'blue.400' },
    { id: 'mid-size', label: 'Mid-Market', desc: 'Focus: L0-L4. Scaling anomaly detection across fragmented SaaS entry points.', color: 'green.400' },
    { id: 'enterprise', label: 'Enterprise', desc: 'Focus: L0-L12. Full corporate liability auditing and human knowledge capital protection.', color: 'pink.400' },
    { id: 'kritis', label: 'KRITIS', desc: 'Focus: L0-L14. Kinetic safety, national security protocols, and sovereign containment.', color: 'purple.400' }
  ];

  const currentIndex = tiers.findIndex(t => t.id === orgSize) || 0;

  return (
    <Box w="full" p={8} bg="rgba(2, 6, 23, 0.6)" backdropFilter="blur(20px)" borderRadius="4xl" border="1px solid" borderColor="whiteAlpha.200">
      <VStack spacing={6}>
        <Heading size="lg" color="white">Governance Depth</Heading>
        <Tabs index={currentIndex >= 0 ? currentIndex : 0} onChange={(i) => setOrgSize(tiers[i].id)} variant="soft-rounded" w="full" colorScheme="pink">
          <TabList bg="whiteAlpha.50" p={2} borderRadius="full" display="flex" justifyContent="space-between">
            {tiers.map(t => <Tab key={t.id} color="whiteAlpha.600" fontSize="xs">{t.label}</Tab>)}
          </TabList>
          <TabPanels>
            {tiers.map(t => (
              <TabPanel key={t.id} pt={6}>
                <VStack align="start" spacing={4}>
                  <Badge bg={t.color} color="white">{t.id.toUpperCase()} PROTOCOL ACTIVE</Badge>
                  <Text color="whiteAlpha.800" fontSize="md">{t.desc}</Text>
                  <SimpleGrid columns={2} spacing={4} w="full" pt={4}>
                    <Box p={4} bg="whiteAlpha.50" borderRadius="xl"><Text fontSize="xs" color="whiteAlpha.500">LIABILITY CAP</Text><Text color="white" fontWeight="bold">98.2%</Text></Box>
                    <Box p={4} bg="whiteAlpha.50" borderRadius="xl"><Text fontSize="xs" color="whiteAlpha.500">AUDIT DEPTH</Text><Text color="white" fontWeight="bold">Full System</Text></Box>
                  </SimpleGrid>
                </VStack>
              </TabPanel>
            ))}
          </TabPanels>
        </Tabs>
      </VStack>
    </Box>
  );
};