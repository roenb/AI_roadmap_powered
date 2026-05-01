import React from "react";
import { Box, Text, VStack, Divider, Link, Icon } from "@chakra-ui/react";
import { ExternalLinkIcon } from "@chakra-ui/icons";

/**
 * CostTransparencyPanel displays the estimated compute cost of the forecast.
 * Positions the system as resource-efficient (CPU-based) vs expensive GPU models.
 */
export const CostTransparencyPanel: React.FC = () => {
  const estimatedCost = "0.08"; // Static baseline as per STORY-CST-012

  return (
    <Box
      p="6"
      bg="whiteAlpha.50"
      borderRadius="lg"
      border="1px solid"
      borderColor="whiteAlpha.100"
      textAlign="left"
    >
      <VStack align="stretch" spacing="3">
        <Text
          fontSize="xs"
          fontWeight="bold"
          color="gray.500"
          textTransform="uppercase"
        >
          Resource Transparency
        </Text>
        <Text fontSize="md" color="whiteAlpha.900">
          Estimated compute cost for this analysis:
          <Box as="span" fontWeight="bold" color="brand.blue">
            {" "}
            ${estimatedCost} USD
          </Box>
        </Text>
        <Text fontSize="sm" color="gray.400">
          Our infrastructure utilizes the SmartTasks Data Fabric running on
          CPU-optimized clusters, reducing overhead by 85% compared to standard
          GPU-dependent LLM workflows.
        </Text>
        <Divider />
        <Link
          href="/enterprise/cost-efficiency"
          isExternal
          fontSize="xs"
          color="brand.blue"
          display="flex"
          alignItems="center"
        >
          Learn more about our sustainable AI constellation{" "}
          <Icon as={ExternalLinkIcon} ml="1" />
        </Link>
      </VStack>
    </Box>
  );
};
