import React, { useState } from "react";
import { Box, SimpleGrid, Heading, Text, VStack, Button, Badge, useColorModeValue } from "@chakra-ui/react";
import { InvariantAccordion } from "./InvariantAccordion";

/**
 * RoadmapNavigator: Dynamically serves deploysmart_ai Sections based on Company Size.
 * This is the 'Bridge' between the Doc v5.0 and the active VOS Engine.
 */
export const RoadmapNavigator: React.FC = () => {
  const [size, setSize] = useState<"startup" | "small" | "enterprise">("startup");

  const roadmapContent = {
    startup: {
      layers: "0 - 2",
      focus: "Compute Caps & Memory Safety",
      sections: ["Section 4: Pressure Model", "Section 6.1: Physical Boundaries"]
    },
    small: {
      layers: "0 - 3.5",
      focus: "Transition Detection & Ecosystem Friction",
      sections: ["Section 6.5: Regime Shifts", "Section 10: Consent Scopes"]
    },
    enterprise: {
      layers: "Full 0 - 6",
      focus: "Existential Safeguards & Regulatory Compliance",
      sections: ["Section 6.7: Global Safeguards", "Section 12: Regulatory Mapping"]
    }
  };

  return (
    <VStack spacing={8} w="full" py={16}>
      <VStack spacing={2}>
        <Heading size="lg" color="white">Select Your Implementation Roadmap</Heading>
        <Text color="gray.400">deploysmart_ai scales its friction based on your organization's mass.</Text>
      </VStack>

      <SimpleGrid columns={3} spacing={4} w="full" maxW="3xl">
        <Button variant={size === "startup" ? "solid" : "outline"} colorScheme="pink" onClick={() => setSize("startup")}>Startup</Button>
        <Button variant={size === "small" ? "solid" : "outline"} colorScheme="pink" onClick={() => setSize("small")}>Small/Mid</Button>
        <Button variant={size === "enterprise" ? "solid" : "outline"} colorScheme="pink" onClick={() => setSize("enterprise")}>Enterprise</Button>
      </SimpleGrid>

      <Box w="full" p={8} bg="whiteAlpha.50" borderRadius="2xl" border="1px solid" borderColor="whiteAlpha.100">
        <VStack align="start" spacing={4}>
          <Badge colorScheme="pink">LAYERS {roadmapContent[size].layers}</Badge>
          <Heading size="md" color="white">{roadmapContent[size].focus}</Heading>
          <Text color="gray.300">Targeted Content from Framework v5.0:</Text>
          <VStack align="start" pl={4} spacing={2}>
            {roadmapContent[size].sections.map(s => <Text key={s} color="brand.pink" fontSize="sm">• {s}</Text>)}
          </VStack>
          <Box w="full" mt={4}>
            <InvariantAccordion />
          </Box>
        </VStack>
      </Box>
    </VStack>
  );
};