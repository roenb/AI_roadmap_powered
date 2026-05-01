import React from "react";
import {
  Accordion,
  AccordionItem,
  AccordionButton,
  AccordionPanel,
  AccordionIcon,
  Box,
  Text,
  VStack,
  HStack,
  Tag,
} from "@chakra-ui/react";

/**
 * ProcessAccordion provides transparency into the AI pipeline and data sources.
 */
export const ProcessAccordion: React.FC = () => {
  const steps = [
    {
      title: "Data Synthesis",
      desc: "Analysis of OECD, McKinsey, and World Economic Forum displacement models.",
      timestamp: new Date().toISOString(),
      type: "Infrastructure",
    },
    {
      title: "SmartTasks Data Fabric",
      desc: "Real-time mapping of occupation tasks against current LLM capability thresholds.",
      timestamp: new Date().toISOString(),
      type: "Analysis",
    },
  ];

  return (
    <VStack align="stretch" spacing="4" w="full">
      <Text
        fontSize="xs"
        fontWeight="bold"
        color="gray.500"
        textTransform="uppercase"
        textAlign="left"
      >
        Process Transparency
      </Text>
      <Accordion allowMultiple>
        {steps.map((step, i) => (
          <AccordionItem
            key={i}
            border="none"
            bg="whiteAlpha.50"
            borderRadius="md"
            mb="2"
          >
            <AccordionButton _hover={{ bg: "whiteAlpha.100" }}>
              <HStack flex="1" textAlign="left">
                <Text fontWeight="600">{step.title}</Text>
                <Tag size="sm" variant="subtle">
                  {step.type}
                </Tag>
              </HStack>
              <AccordionIcon />
            </AccordionButton>
            <AccordionPanel pb="4">
              <Text color="whiteAlpha.700" fontSize="sm">
                {step.desc}
              </Text>
              <Text fontSize="xx-small" color="gray.600" mt="2">
                SYSTEM_LOG_TS: {step.timestamp}
              </Text>
            </AccordionPanel>
          </AccordionItem>
        ))}
      </Accordion>
    </VStack>
  );
};
