import React from 'react';
import { Box, Text, HStack, Icon, Badge, VStack } from '@chakra-ui/react';
import { FaExclamationTriangle, FaNewspaper } from 'react-icons/fa';
import { motion } from 'framer-motion';

const MotionBox = motion(Box);

interface RealityProps {
  source: string;
  headline: string;
  date: string;
}

export const RealityAnchor = ({ source, headline, date }: RealityProps) => {
  return (
    <MotionBox
      initial={{ opacity: 0, scale: 0.9 }} 
      whileInView={{ opacity: 1, scale: 1 }}
      viewport={{ once: true, margin: "-10%" }}
      transition={{ duration: 0.5 }}
      position="relative"
      py={8}
      w="full"
      display="flex"
      justifyContent="center"
      alignItems="center"
      zIndex={1}
    >
      {/* The Container - Breaks the line visually */}
      <Box 
        bg="#050a14" 
        border="1px solid" 
        borderColor="red.600" 
        p={4} 
        borderRadius="lg"
        maxW="md"
        w="90%"
        boxShadow="0 0 20px rgba(229, 62, 62, 0.15)"
        position="relative"
      >
        {/* Connector Dots to Vertical Line */}
        <Box position="absolute" top="-1px" left="50%" transform="translate(-50%, -50%)" w="8px" h="8px" bg="red.600" borderRadius="full" />
        <Box position="absolute" bottom="-1px" left="50%" transform="translate(-50%, 50%)" w="8px" h="8px" bg="red.600" borderRadius="full" />

        <VStack align="start" spacing={2}>
            <HStack justify="space-between" w="full">
                <HStack color="red.400">
                    <Icon as={FaExclamationTriangle} size="xs" />
                    <Text fontSize="xs" fontWeight="bold" letterSpacing="widest">REALITY CHECK</Text>
                </HStack>
                <Badge colorScheme="red" variant="outline" fontSize="xx-small">{date}</Badge>
            </HStack>
            
            <Text fontSize="sm" fontWeight="bold" color="white" lineHeight="shorter">
                "{headline}"
            </Text>
            
            <HStack pt={1}>
                <Icon as={FaNewspaper} color="gray.600" w={3} h={3} />
                <Text fontSize="xs" color="gray.500" fontFamily="monospace">SOURCE: {source}</Text>
            </HStack>
        </VStack>
      </Box>
    </MotionBox>
  );
};