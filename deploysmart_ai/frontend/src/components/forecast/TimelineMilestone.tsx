import React from 'react';
import { Box, HStack, VStack, Text, Circle, Badge, Heading } from '@chakra-ui/react';
import { motion } from 'framer-motion';

const MotionBox = motion(Box);

interface MilestoneProps {
  year: string;
  title: string;
  description: string;
  impact: string;
  isLeft?: boolean;
}

export const TimelineMilestone = ({ year, title, description, impact, isLeft = true }: MilestoneProps) => {
  return (
    <HStack 
      w="full" 
      align="start" 
      spacing={0} 
      justify={isLeft ? "flex-end" : "flex-start"}
      position="relative"
      py={8}
    >
      {/* Content Card */}
      <MotionBox
        initial={{ opacity: 0, x: isLeft ? -50 : 50 }}
        whileInView={{ opacity: 1, x: 0 }}
        viewport={{ once: true, margin: "-50px" }}
        w={{ base: "calc(100% - 40px)", md: "45%" }}
        mr={isLeft ? 8 : 0}
        ml={isLeft ? 0 : 8}
        textAlign={isLeft ? "right" : "left"}
      >
        <VStack 
          align={isLeft ? "flex-end" : "flex-start"} 
          spacing={2} 
          bg="whiteAlpha.50" 
          p={6} 
          borderRadius="xl"
          border="1px solid rgba(255,255,255,0.05)"
          _hover={{ borderColor: "cyan.500", bg: "whiteAlpha.100" }}
          transition="all 0.3s ease"
        >
          <Text color="cyan.400" fontWeight="bold" fontFamily="mono">{year}</Text>
          <Heading size="md" color="white">{title}</Heading>
          <Text color="gray.400" fontSize="sm">{description}</Text>
          <Badge colorScheme={impact === "HIGH" ? "red" : "orange"} variant="subtle" fontSize="xs">
            IMPACT: {impact}
          </Badge>
        </VStack>
      </MotionBox>

      {/* Center Marker */}
      <Box position="absolute" left={{ base: "20px", md: "50%" }} transform="translateX(-50%)">
        <Circle size="16px" bg="cyan.500" border="4px solid rgba(0,0,0,0.8)" boxShadow="0 0 15px cyan" />
      </Box>
    </HStack>
  );
};

export default TimelineMilestone;