import React from 'react';
import { Box, Text, VStack, Icon } from '@chakra-ui/react';
import { FaQuoteLeft } from 'react-icons/fa';
import { motion } from 'framer-motion';

const MotionBox = motion(Box);

interface BridgeProps {
  content: string;
  insight: string;
}

export const TimelineBridge = ({ content, insight }: BridgeProps) => {
  return (
    <MotionBox
      initial={{ opacity: 0 }} 
      whileInView={{ opacity: 1 }}
      viewport={{ once: true, margin: "-10%" }}
      transition={{ duration: 1 }}
      position="relative"
      py={16}
      textAlign="center"
      w="full"
      display="flex"
      justifyContent="center"
      alignItems="center"
    >
      {/* Glowing Backdrop */}
      <Box 
        position="absolute" 
        w="300px" h="100px" 
        bg="purple.900" 
        filter="blur(60px)" 
        opacity={0.3} 
        zIndex={0} 
      />

      <VStack spacing={4} position="relative" zIndex={1} maxW="lg">
        <Icon as={FaQuoteLeft} color="purple.400" w={6} h={6} opacity={0.5} />
        <Text 
          fontSize="xl" 
          fontWeight="light" 
          fontStyle="italic" 
          color="purple.100" 
          lineHeight="tall"
        >
          "{content}"
        </Text>
        <Text 
          fontSize="xs" 
          color="cyan.400" 
          letterSpacing="widest" 
          textTransform="uppercase"
          borderTop="1px solid"
          borderColor="whiteAlpha.200"
          pt={2}
        >
          SIGNAL: {insight}
        </Text>
      </VStack>
    </MotionBox>
  );
};