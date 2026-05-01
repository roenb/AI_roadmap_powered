import React from 'react';
import { Box, VStack, Heading, Text, SimpleGrid, Icon, Badge, HStack } from '@chakra-ui/react';
import { FaChessKing, FaBalanceScale, FaUsers, FaLightbulb } from 'react-icons/fa';

const CHALLENGES = [
    {
        icon: FaChessKing,
        title: "Sovereignty Paradox",
        question: "If an AI Agent makes a profitable decision that violates ethical norms, who is responsible?",
        tag: "GOVERNANCE"
    },
    {
        icon: FaUsers,
        title: "The Human-in-the-Loop",
        question: "Are your employees training their replacements, or auditing their new assistants?",
        tag: "WORKFORCE"
    },
    {
        icon: FaBalanceScale,
        title: "Algorithmic Bias",
        question: "How do you audit a neural network's decision-making process for inherent systemic bias?",
        tag: "ETHICS"
    }
];

export const LeadershipChallenge = () => {
  return (
    <Box py={16}>
        <VStack spacing={10}>
            <VStack spacing={2} textAlign="center">
                <Heading size="xl" color="white" className="font-burst">EXECUTIVE CHALLENGE</Heading>
                <Text color="gray.400">Critical questions for the leadership transition.</Text>
            </VStack>
            
            <SimpleGrid columns={{ base: 1, md: 3 }} spacing={8} w="full">
                {CHALLENGES.map((c, i) => (
                    <Box 
                        key={i} 
                        bg="rgba(255,255,255,0.03)" 
                        border="1px solid rgba(255,255,255,0.1)" 
                        p={6} 
                        borderRadius="xl"
                        _hover={{ bg: "rgba(255,255,255,0.06)", transform: "translateY(-5px)", borderColor: "purple.500" }}
                        transition="all 0.3s ease"
                    >
                        <VStack align="start" spacing={4}>
                            <HStack justify="space-between" w="full">
                                <Icon as={c.icon} w={6} h={6} color="purple.400" />
                                <Badge colorScheme="purple" variant="outline" fontSize="xx-small">{c.tag}</Badge>
                            </HStack>
                            <Heading size="md" color="white">{c.title}</Heading>
                            <Text color="gray.400" fontSize="sm">{c.question}</Text>
                        </VStack>
                    </Box>
                ))}
            </SimpleGrid>
        </VStack>
    </Box>
  );
};

export default LeadershipChallenge;