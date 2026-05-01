import React from "react";
import { Accordion, AccordionItem, AccordionButton, AccordionPanel, Box, Badge, Text } from "@chakra-ui/react";

/**
 * InvariantAccordion: Visualizes Section 5 (System Invariants) for Human Ingestion.
 * Bridges the gap between technical code and storytelling docs.
 */
export const InvariantAccordion: React.FC = () => {
  const invariants = [
    { id: "inv-2", title: "Non-Learning Reset", desc: "Model cannot optimize based on safety-triggered payouts.", layer: 1 },
    { id: "inv-3", title: "Clocked Evaluation", desc: "Pressure is only assessed at 15s mechanical ticks.", layer: 0 }
  ];

  return (
    <Accordion allowToggle>
      {invariants.map((inv) => (
        <AccordionItem key={inv.id} border="none" mb={2}>
          <AccordionButton bg="whiteAlpha.50" _hover={{ bg: "whiteAlpha.100" }} borderRadius="md">
            <Box flex="1" textAlign="left">
              <Badge colorScheme="pink" mr={3}>{inv.id}</Badge>
              <Text as="span" fontSize="sm" fontWeight="bold">{inv.title}</Text>
            </Box>
          </AccordionButton>
          <AccordionPanel pb={4} fontSize="xs" color="gray.400">
            {inv.desc}
            <Text mt={2} color="brand.pink">ACTIVE ENFORCEMENT: LAYER {inv.layer}</Text>
          </AccordionPanel>
        </AccordionItem>
      ))}
    </Accordion>
  );
};