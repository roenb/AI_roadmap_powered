import React from 'react';
import { Box, VStack, Heading, Text, SimpleGrid, Badge, Button, Icon } from '@chakra-ui/react';
import { FaBuilding, FaChartLine, FaShieldAlt } from 'react-icons/fa';

export const CorporateRoadmap = ({ companyName }: { companyName: string }) => {
  return (
    <Box minH="100vh" bg="black" py={20} px={8}>
        <VStack spacing={12} align="center">
            
            <Badge colorScheme="orange" variant="solid" px={4} py={1}>ENTERPRISE RISK DETECTED</Badge>
            
            <VStack textAlign="center" spacing={4}>
                <Heading color="white" size="2xl" className="font-burst">
                    {companyName.toUpperCase()} <Box as="span" color="gray.500">IS AT A CROSSROADS</Box>
                </Heading>
                <Text color="gray.400" maxW="2xl" fontSize="xl">
                    Our data indicates that 60% of {companyName}'s current workforce workflow is eligible for autonomous agent delegation by 2026.
                </Text>
            </VStack>

            <SimpleGrid columns={{ base: 1, md: 3 }} spacing={10} w="full" maxW="6xl">
                {[ 
                    { icon: FaBuilding, title: "The Legacy Trap", text: "Your current infrastructure blocks AGI magnification." },
                    { icon: FaChartLine, title: "The Productivity Gap", text: "Competitors implementing our framework see 10x output." },
                    { icon: FaShieldAlt, title: "The Governance Wall", text: "You lack the 'Thin Margin' controls for safe AI rollout." }
                ].map((item, i) => (
                    <Box key={i} bg="whiteAlpha.100" p={8} borderRadius="xl" border="1px solid" borderColor="whiteAlpha.200">
                        <Icon as={item.icon} w={10} h={10} color="orange.400" mb={4} />
                        <Heading size="md" color="white" mb={2}>{item.title}</Heading>
                        <Text color="gray.400">{item.text}</Text>
                    </Box>
                ))}
            </SimpleGrid>

            <Box bg="orange.900" p={10} borderRadius="2xl" textAlign="center" border="1px solid" borderColor="orange.500">
                <Heading size="lg" color="white" mb={4}>Secure Your Organization's Future</Heading>
                <Text color="orange.200" mb={8}>Deploy the DeploySmart Framework across your enterprise.</Text>
                <Button size="lg" colorScheme="orange">SCHEDULE EXECUTIVE BRIEFING</Button>
            </Box>

        </VStack>
    </Box>
  );
};