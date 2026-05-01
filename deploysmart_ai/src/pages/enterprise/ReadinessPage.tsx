import React from "react";
import {
  Box,
  VStack,
  Heading,
  Text,
  UnorderedList,
  ListItem,
  Button,
} from "@chakra-ui/react";
import { KnowledgeBaseTemplate } from "../knowledge/KnowledgeBaseTemplate";

/**
 * ReadinessPage addresses the risks of incorrect AI implementation.
 * Serves as the primary conversion surface for the 'Company AI Readiness Snapshot'.
 */
export const ReadinessPage: React.FC = () => {
  const PageContent = (
    <VStack align="stretch" spacing="8">
      <Box>
        <Heading size="md" mb="4" color="brand.pink">
          The Hidden Cost of Misalignment
        </Heading>
        <Text mb="4">
          Implementation without behavioral awareness leads to "Shadow AI"—where
          systems are deployed but fail to integrate with existing human
          workflows, resulting in fragmented data silos and resource drain.
        </Text>
        <UnorderedList spacing="3" pl="5">
          <ListItem>
            Model Drift: Systems losing accuracy due to lack of local context.
          </ListItem>
          <ListItem>
            Organizational Friction: High displacement anxiety lowering
            productivity.
          </ListItem>
          <ListItem>
            Compute Inefficiency: Over-spending on GPU clusters for standard
            tasks.
          </ListItem>
        </UnorderedList>
      </Box>

      <Box
        p="8"
        borderRadius="lg"
        bg="whiteAlpha.50"
        border="1px solid"
        borderColor="brand.blueAlpha"
      >
        <Heading size="lg" mb="4">
          Request Your Readiness Roadmap
        </Heading>
        <Text mb="6">
          Our team provides a detailed analysis of your organization's current
          task fabric and identifies high-leverage entry points for
          CPU-optimized AI implementation.
        </Text>
        <Button colorScheme="blue" size="lg" w="full">
          Request Free Readiness Snapshot
        </Button>
      </Box>
    </VStack>
  );

  return (
    <KnowledgeBaseTemplate
      title="AI Readiness & Implementation Safety"
      subtitle="How your organization's AI might suffer if not implemented with behavioral intelligence."
      lastUpdated="December 2025"
      content={PageContent}
    />
  );
};
