import React from "react";
import { Box, Heading, Text, VStack, Container } from "@chakra-ui/react";
import MainLayout from "../../components/Layout/MainLayout";

/**
 * Readiness History: Repurposed as a public log of framework simulations.
 * Removed legacy useAuth and useTranslation to fix build ReferenceErrors during static export.
 */
export default function ReadinessHistoryPage() {
  return (
    <MainLayout>
      <Container maxW="container.lg" py={12}>
        <VStack spacing={8} align="start">
          <Box>
            <Heading color="white" size="xl">Global Simulation Logs</Heading>
            <Text color="gray.400" mt={2}>
              Historical traces of deploysmart_ai v5.0 mechanical plate behavior across the network.
            </Text>
          </Box>
          <Box w="full" p={10} bg="whiteAlpha.50" borderRadius="3xl" border="1px solid" borderColor="whiteAlpha.100">
             <Text color="gray.500" fontStyle="italic">No public simulations recorded in the current session cycle.</Text>
          </Box>
        </VStack>
      </Container>
    </MainLayout>
  );
}