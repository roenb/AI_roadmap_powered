import React, { useState } from 'react';
import { Box, SimpleGrid, VStack, Heading, Text, Input, Button, Icon, HStack, Badge, useDisclosure } from '@chakra-ui/react';
import { FaGlobeAmericas, FaFingerprint, FaArrowRight, FaChartLine, FaSearch } from 'react-icons/fa';
import { useUserProfile } from '../context/UserProfileContext';
import { DataLiberationModal } from './DataLiberationModal';
import { motion } from 'framer-motion';

const MotionBox = motion(Box);

export const ConversionGateway = () => {
  const { isOpen, onOpen, onClose } = useDisclosure();
  const { isLoaded } = useUserProfile();
  const [hovered, setHovered] = useState<'left' | 'right' | null>(null);

  return (
    <Box py={24} position="relative">
        {/* SECTION HEADER */}
        <VStack spacing={4} textAlign="center" mb={16}>
            <Badge colorScheme="cyan" variant="outline" fontSize="xs" letterSpacing="widest" px={3} py={1}>
                STRATEGIC ALIGNMENT
            </Badge>
            <Heading className="font-burst" size="3xl" color="white">
                DEFINE YOUR ENGAGEMENT
            </Heading>
            <Text color="gray.400" maxW="xl" fontSize="lg">
                The market is shifting. Choose the depth of intelligence required for your next move.
            </Text>
        </VStack>

        <SimpleGrid columns={{ base: 1, md: 2 }} spacing={12} alignItems="stretch">
            
            {/* OPTION A: MACRO (Newsletter) */}
            <MotionBox 
                onMouseEnter={() => setHovered('left')}
                onMouseLeave={() => setHovered(null)}
                animate={hovered === 'right' ? { opacity: 0.5, scale: 0.98 } : { opacity: 1, scale: 1 }}
                transition={{ duration: 0.4 }}
                className="vos-glass"
                p={10}
                borderRadius="2xl"
                border="1px solid"
                borderColor={hovered === 'left' ? "cyan.400" : "whiteAlpha.100"}
                bgGradient="linear(to-b, rgba(0,100,255,0.05), rgba(0,0,0,0.8))"
                position="relative"
                overflow="hidden"
                display="flex"
                flexDirection="column"
                justifyContent="space-between"
            >
                <Box>
                    <HStack mb={6} color="cyan.300" spacing={4}>
                        <Box p={3} bg="cyan.900" borderRadius="full">
                            <Icon as={FaGlobeAmericas} w={6} h={6} />
                        </Box>
                        <VStack align="start" spacing={0}>
                            <Heading size="md" letterSpacing="wider">MACRO MONITORING</Heading>
                            <Text fontSize="xs" color="cyan.500" fontWeight="bold">GLOBAL TRENDS</Text>
                        </VStack>
                    </HStack>
                    <Text color="gray.300" fontSize="lg" lineHeight="tall" mb={8}>
                        Keep a pulse on the market. Receive our weekly executive digest on AI displacement patterns, industry shifts, and emerging opportunities.
                    </Text>
                    <VStack align="start" spacing={3} mb={8}>
                        <HStack color="gray.400"><Icon as={FaChartLine} color="cyan.500" /><Text fontSize="sm">Weekly Displacement Metrics</Text></HStack>
                        <HStack color="gray.400"><Icon as={FaChartLine} color="cyan.500" /><Text fontSize="sm">Industry Pivot Signals</Text></HStack>
                        <HStack color="gray.400"><Icon as={FaChartLine} color="cyan.500" /><Text fontSize="sm">High-Level Strategy Briefing</Text></HStack>
                    </VStack>
                </Box>

                <Box>
                    <Input 
                        placeholder="Corporate Email Address" 
                        mb={4} 
                        bg="blackAlpha.600" 
                        border="1px solid" 
                        borderColor="gray.700"
                        _focus={{ borderColor: 'cyan.500' }}
                    />
                    <Button 
                        w="full" h="60px" 
                        colorScheme="cyan" variant="outline" 
                        _hover={{ bg: "cyan.900" }}
                        letterSpacing="widest"
                        fontWeight="bold"
                    >
                        JOIN INTELLIGENCE FEED
                    </Button>
                </Box>
            </MotionBox>

            {/* OPTION B: MICRO (Simulation) */}
            <MotionBox 
                onMouseEnter={() => setHovered('right')}
                onMouseLeave={() => setHovered(null)}
                animate={hovered === 'left' ? { opacity: 0.5, scale: 0.98 } : { opacity: 1, scale: 1.02 }}
                transition={{ duration: 0.4 }}
                className="vos-glass"
                p={10}
                borderRadius="2xl"
                border="1px solid"
                borderColor={hovered === 'right' ? "brand.neonPink" : "whiteAlpha.200"}
                bgGradient="linear(to-b, rgba(255,0,100,0.05), rgba(0,0,0,0.8))"
                position="relative"
                overflow="hidden"
                display="flex"
                flexDirection="column"
                justifyContent="space-between"
                boxShadow={hovered === 'right' ? "0 0 30px rgba(255, 0, 100, 0.15)" : "none"}
            >
                <Box>
                    <HStack mb={6} color="brand.neonPink" spacing={4}>
                        <Box p={3} bg="pink.900" borderRadius="full">
                            <Icon as={FaFingerprint} w={6} h={6} />
                        </Box>
                        <VStack align="start" spacing={0}>
                            <Heading size="md" letterSpacing="wider">MICRO SIMULATION</Heading>
                            <Text fontSize="xs" color="pink.400" fontWeight="bold">PERSONAL VECTORS</Text>
                        </VStack>
                    </HStack>
                    <Text color="white" fontSize="lg" lineHeight="tall" fontWeight="medium" mb={8}>
                        Run the physics engine on your own career history. Identify your specific exposure risks and discover your highest-leverage pivot points.
                    </Text>
                    <VStack align="start" spacing={3} mb={8}>
                        <HStack color="pink.100"><Icon as={FaSearch} color="brand.neonPink" /><Text fontSize="sm" fontWeight="bold">Personalized Risk Score</Text></HStack>
                        <HStack color="pink.100"><Icon as={FaSearch} color="brand.neonPink" /><Text fontSize="sm" fontWeight="bold">Skill Gap Analysis</Text></HStack>
                        <HStack color="pink.100"><Icon as={FaSearch} color="brand.neonPink" /><Text fontSize="sm" fontWeight="bold">Targeted Role Evolution</Text></HStack>
                    </VStack>
                </Box>

                <Button 
                    w="full" h="60px" 
                    bgGradient="linear(to-r, brand.neonPink, pink.600)"
                    color="white"
                    _hover={{ bgGradient: "linear(to-r, pink.500, brand.neonPink)", transform: "scale(1.02)" }}
                    rightIcon={<FaArrowRight />}
                    onClick={onOpen}
                    letterSpacing="widest"
                    fontWeight="bold"
                    boxShadow="0 0 20px rgba(255,0,100,0.3)"
                >
                    {isLoaded ? "VIEW FULL REPORT" : "RUN PERSONAL AUDIT"}
                </Button>
            </MotionBox>
        </SimpleGrid>

        <DataLiberationModal isOpen={isOpen} onClose={onClose} />
    </Box>
  );
};