import React from 'react';
import { Box, Text, HStack } from '@chakra-ui/react';
import { motion } from 'framer-motion';

const SIGNALS = [
  "KLARNA: AI ASSISTANT MANAGING 2.3M CONVERSATIONS (2/3 OF TOTAL VOLUME)",
  "GITHUB: 55% OF ALL NEW CODE LINES ARE NOW AI-GENERATED",
  "IBM: PAUSING HIRING FOR 7,800 ROLES REPLACEABLE BY AI",
  "JPMORGAN: CASHFLOW MODELING AUTOMATION REDUCES MANUAL WORK BY 90%",
  "GARTNER: BY 2026, 20% OF ORGS WILL FLATTEN HIERARCHY DUE TO AGENTIC AI",
  "NVIDIA: 'CEO OF THE FUTURE WILL BE A PROMPT ENGINEER'"
];

export const SignalStream = () => {
  return (
    <Box 
      w="full" 
      bg="blackAlpha.800" 
      borderTop="1px solid" 
      borderBottom="1px solid" 
      borderColor="whiteAlpha.100"
      overflow="hidden"
      py={3}
      position="relative"
      _before={{ 
        content: '"LIVE SIGNAL FEED"', 
        position: 'absolute', 
        left: 0, top: 0, bottom: 0, 
        bg: 'brand.electricBlue', 
        color: 'black', 
        fontSize: 'xs', 
        fontWeight: 'bold', 
        display: 'flex', 
        alignItems: 'center', 
        px: 3, 
        zIndex: 2 
      }}
    >
      <motion.div
        animate={{ x: ["0%", "-100%"] }}
        transition={{ repeat: Infinity, duration: 40, ease: "linear" }}
        style={{ display: "flex", whiteSpace: "nowrap" }}
      >
        <HStack spacing={12} pl={40}>
          {[...SIGNALS, ...SIGNALS].map((signal, i) => (
            <HStack key={i} spacing={2}>
                <Box w="6px" h="6px" bg="red.500" borderRadius="full" boxShadow="0 0 8px red" />
                <Text 
                    color="whiteAlpha.800" 
                    fontSize="xs" 
                    fontFamily="monospace" 
                    letterSpacing="widest"
                >
                    {signal}
                </Text>
            </HStack>
          ))}
        </HStack>
      </motion.div>
    </Box>
  );
};