import React from "";
import {
  Box,
  Heading,
  Text,
  VStack,
  UnorderedList,
  ListItem,
  Alert,
  AlertIcon,
} from "@chakra-ui/react";
import { KnowledgeBaseTemplate } from "./KnowledgeBaseTemplate";
import { EnterpriseLeadForm } from "../../components/forms/EnterpriseLeadForm";

/**
 * Deep-dive page focusing on the risks of poor AI implementation.
 * Designed to convert high-intent users interested in 'Safety'.
 */
export const ImplementationSafety: React.FC = () => {
  const Content = (
    <VStack align="stretch" spacing="6">
      <Text>
        When AI systems are deployed without **Behavioral Intelligence**, the
        result is often organizational friction. Implementation failure is
        rarely a technical limitation; it is a failure to map the **Task
        Fabric** of your human workforce.
      </Text>

      <Heading size="sm" color="brand.pink">
        The Risk of 'Shadow AI'
      </Heading>
      <Text>
        Misaligned deployments create hidden inefficiencies, including model
        drift and data silos that bypass institutional governance.
      </Text>

      <Alert
        status="warning"
        bg="brand.darkNavy"
        border="1px solid"
        borderColor="orange.800"
      >
        <AlertIcon />
        Organizations without a clear AI Roadmap suffer an average 40% increase
        in redundant compute spend within 12 months.
      </Alert>

      <Box py="8">
        <EnterpriseLeadForm />
      </Box>
    </VStack>
  );

  return (
    <KnowledgeBaseTemplate
      title="AI Readiness & Implementation Safety"
      subtitle="Preventing organizational drift through behavioral orchestration."
      lastUpdated="December 2025"
      content={Content}
    />
  );
};
