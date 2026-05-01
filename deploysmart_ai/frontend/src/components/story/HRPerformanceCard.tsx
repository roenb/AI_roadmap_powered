import React from 'react';
import { Box, VStack, Heading, Text, Icon, List, ListItem, ListIcon, HStack } from '@chakra-ui/react';
import { FaUserEdit, FaCheckCircle } from 'react-icons/fa';
import { motion } from 'framer-motion';

const MotionBox = motion(Box);

export const HRPerformanceCard = () => {
  return (
    <MotionBox
      initial={{ opacity: 0, x: 20 }}
      whileInView={{ opacity: 1, x: 0 }}
      viewport={{ once: true }}
      p={8}
      bg="rgba(20, 20, 30, 0.4)"
      borderRight="4px solid"
      borderColor="orange.400"
      borderRadius="lg"
      backdropFilter="blur(10px)"
      my={10}
    >
      <VStack align="start" spacing={4}>
        <HStack>
            <Icon as={FaUserEdit} color="orange.400" w={6} h={6} />
            <Heading size="md" color="white">Performance Review 2.0</Heading>
        </HStack>
        
        <Text color="gray.300" fontSize="md">
            "Hours worked" is a dead metric. In the agentic era, you are evaluated on:
        </Text>

        <List spacing={3} color="gray.400" fontSize="sm">
            <ListItem>
                <ListIcon as={FaCheckCircle} color="orange.400" />
                <b>Prompt Efficacy:</b> How well you direct your synthetic team.
            </ListItem>
            <ListItem>
                <ListIcon as={FaCheckCircle} color="orange.400" />
                <b>Error Mitigation:</b> How quickly you catch and correct agent hallucinations.
            </ListItem>
            <ListItem>
                <ListIcon as={FaCheckCircle} color="orange.400" />
                <b>System Optimization:</b> Improving the underlying workflows.
            </ListItem>
        </List>
      </VStack>
    </MotionBox>
  );
};

export default HRPerformanceCard;