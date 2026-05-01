import React from 'react';
import { Box, VStack, HStack, Text, Accordion, AccordionItem, AccordionButton, AccordionPanel, AccordionIcon, Badge, Icon } from '@chakra-ui/react';
import { FaUserShield, FaExclamationTriangle } from 'react-icons/fa';

const QUESTIONS = [
  {
    q: "Who owns the weights of our internal models?",
    a: "If the answer is 'Microsoft' or 'OpenAI', we do not have a business strategy. We have a subscription dependency.",
    severity: "CRITICAL"
  },
  {
    q: "If our primary LLM provider goes offline for 48 hours, does revenue stop?",
    a: "This tests our 'Sovereign Fallback' capability. Most companies fail this audit immediately.",
    severity: "HIGH"
  },
  {
    q: "Are we automating tasks or automating cognition?",
    a: "Automating tasks saves time. Automating cognition atrophies skill. We must distinguish between 'Toil' and 'Training'.",
    severity: "MEDIUM"
  },
  {
    q: "What is our 'Human-in-the-Loop' Invariant?",
    a: "There must be a defined threshold where a human signature is mathematically required. If this doesn't exist, we are already a synthetic organization.",
    severity: "CRITICAL"
  }
];

export const LeadershipAudit = () => {
  return (
    <Box mt={6} p={1} bgGradient="linear(to-b, brand.neonPink, purple.900)" borderRadius="xl">
      <Box bg="blackAlpha.900" p={5} borderRadius="xl">
        <VStack align="start" spacing={4} mb={4}>
          <HStack>
            <Icon as={FaUserShield} color="brand.neonPink" />
            <Text fontWeight="bold" color="white" fontSize="sm" letterSpacing="widest">EXECUTIVE INTERROGATION</Text>
          </HStack>
          <Text fontSize="xs" color="gray.400">Ask these 4 questions in your next All-Hands meeting.</Text>
        </VStack>

        <Accordion allowToggle>
          {QUESTIONS.map((item, i) => (
            <AccordionItem key={i} borderTop="1px solid" borderBottom="none" borderColor="whiteAlpha.200">
              <h2>
                <AccordionButton _hover={{ bg: "whiteAlpha.100" }} py={3}>
                  <Box flex="1" textAlign="left">
                    <Text fontSize="sm" fontWeight="bold" color="white">{item.q}</Text>
                  </Box>
                  <Badge colorScheme={item.severity === 'CRITICAL' ? 'red' : 'orange'} fontSize="xx-small" mr={2}>{item.severity}</Badge>
                  <AccordionIcon color="gray.500" />
                </AccordionButton>
              </h2>
              <AccordionPanel pb={4}>
                <Text fontSize="xs" color="brand.neonPink" borderLeft="2px solid" borderColor="brand.neonPink" pl={3}>
                  {item.a}
                </Text>
              </AccordionPanel>
            </AccordionItem>
          ))}
        </Accordion>
      </Box>
    </Box>
  );
};