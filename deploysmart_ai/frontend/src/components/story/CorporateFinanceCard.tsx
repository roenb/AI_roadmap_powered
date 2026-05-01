import React from 'react';
import { Box, VStack, Heading, Text, Icon, Badge, HStack } from '@chakra-ui/react';
import { FaChartPie, FaMoneyBillWave } from 'react-icons/fa';
import { motion } from 'framer-motion';

const MotionBox = motion(Box);

export const CorporateFinanceCard = () => {
  return (
    <MotionBox
      initial={{ opacity: 0, x: -20 }}
      whileInView={{ opacity: 1, x: 0 }}
      viewport={{ once: true }}
      p={8}
      bg="rgba(20, 20, 30, 0.4)"
      borderLeft="4px solid"
      borderColor="green.400"
      borderRadius="lg"
      backdropFilter="blur(10px)"
      my={10}
    >
      <VStack align="start" spacing={4}>
        <HStack>
            <Icon as={FaMoneyBillWave} color="green.400" w={6} h={6} />
            <Heading size="md" color="white">The Bottom Line Shift</Heading>
        </HStack>
        
        <Text color="gray.300" fontSize="md">
            As agentic workflows scale, corporate budgets are shifting from <b>Headcount</b> to <b>Compute</b>. 
            Your department's value is no longer measured by the number of seats, but by the efficiency of its automated output.
        </Text>

        <HStack spacing={4}>
            <Badge colorScheme="red" variant="subtle">OPEX: -30% (Labor)</Badge>
            <Badge colorScheme="green" variant="subtle">CAPEX: +50% (Infrastructure)</Badge>
        </HStack>
      </VStack>
    </MotionBox>
  );
};

export default CorporateFinanceCard;