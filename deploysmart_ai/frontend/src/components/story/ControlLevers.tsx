import React, { useState } from 'react';
import { Box, SimpleGrid, VStack, HStack, Text, Icon, Badge, Button, Collapse, useDisclosure } from '@chakra-ui/react';
import { FaShieldAlt, FaHandPaper, FaMicrochip, FaChevronDown, FaChevronUp, FaCheckCircle, FaBalanceScale, FaAtom, FaRobot } from 'react-icons/fa';
import { motion } from 'framer-motion';

// --- THEME CONSTANTS ---
const THEME_PINK = "#FF5A5F";
const THEME_BLUE = "#00F0FF";

const MotionBox = motion(Box);

const LeverCard = ({ title, subtitle, icon, color, variable, effect, strategies }: any) => {
  const { isOpen, onToggle } = useDisclosure();
  
  return (
    <MotionBox 
      whileHover={{ y: -5 }}
      bg="rgba(255, 255, 255, 0.03)" 
      border="1px solid" 
      borderColor="whiteAlpha.100" 
      borderRadius="xl" 
      p={6}
      position="relative"
      overflow="hidden"
      transition="all 0.3s"
    >
        {/* HEADER */}
        <HStack justify="space-between" mb={4}>
            <HStack spacing={3}>
                <Box p={2} bg={`${color}.900`} borderRadius="lg">
                    <Icon as={icon} color={`${color}.400`} boxSize={5} />
                </Box>
                <VStack align="start" spacing={0}>
                    <Text fontSize="sm" fontWeight="bold" color="white">{title}</Text>
                    <Text fontSize="xs" color="gray.500">{subtitle}</Text>
                </VStack>
            </HStack>
            <Badge variant="outline" colorScheme={color} fontSize="xx-small">{variable}</Badge>
        </HStack>

        {/* EFFECT METRIC */}
        <HStack mb={6} spacing={4} bg="blackAlpha.400" p={3} borderRadius="md">
            <Text fontSize="xs" fontWeight="bold" color="gray.400">NET EFFECT:</Text>
            <Text fontSize="xs" fontWeight="bold" color={`${color}.300`}>{effect}</Text>
        </HStack>

        {/* STRATEGY LIST */}
        <VStack align="stretch" spacing={2}>
            {strategies.slice(0, isOpen ? undefined : 2).map((strat: any, i: number) => (
                <HStack key={i} align="start" spacing={3}>
                    <Icon as={FaCheckCircle} color="gray.600" boxSize={3} mt={1} />
                    <Box>
                        <Text fontSize="xs" color="gray.300" fontWeight="bold">{strat.name}</Text>
                        <Text fontSize="xx-small" color="gray.500">{strat.desc}</Text>
                    </Box>
                </HStack>
            ))}
        </VStack>

        {/* EXPAND BUTTON */}
        <Button 
            size="xs" 
            variant="ghost" 
            w="full" 
            mt={4} 
            color="gray.500" 
            rightIcon={isOpen ? <FaChevronUp /> : <FaChevronDown />}
            onClick={onToggle}
            _hover={{ bg: 'whiteAlpha.50', color: 'white' }}
        >
            {isOpen ? "COLLAPSE PROTOCOLS" : "VIEW IAIso PROTOCOLS"}
        </Button>

        {/* DECORATIVE GLOW */}
        <Box 
            position="absolute" 
            top="-50%" 
            right="-50%" 
            w="100%" 
            h="100%" 
            bg={`radial-gradient(circle, ${color === 'cyan' ? THEME_BLUE : (color === 'purple' ? '#9F7AEA' : THEME_PINK)}10 0%, transparent 70%)`} 
            pointerEvents="none"
        />
    </MotionBox>
  );
};

export const ControlLevers = () => {
  return (
    <Box w="full" mt={8}>
        <HStack mb={6} spacing={3}>
            <Box w="3px" h="20px" bg={THEME_BLUE} />
            <Text fontSize="sm" fontWeight="bold" color="white" letterSpacing="widest">
                VELOCITY CONTROL SYSTEMS (IAIso FRAMEWORK)
            </Text>
        </HStack>

        <SimpleGrid columns={{ base: 1, md: 3 }} spacing={6}>
            
            {/* LEVER 1: FRICTION (Regulatory) */}
            <LeverCard 
                title="Regulatory Anchors"
                subtitle="Increase Market Friction"
                icon={FaShieldAlt}
                color="cyan"
                variable="+ FRICTION"
                effect="Slows Deployment Velocity"
                strategies={[
                    { name: "Compliance Shields", desc: "Align with EU AI Act (Art. 9) & NIST RMF to force legal review loops." },
                    { name: "Data Sovereignty", desc: "Enforce GDPR data boundaries to prevent reckless model training." },
                    { name: "Audit Trails", desc: "Mandatory logging of all agentic decisions for liability mapping." }
                ]}
            />

            {/* LEVER 2: ENTROPY (Human) */}
            <LeverCard 
                title="Human-in-the-Loop"
                subtitle="Preserve Task Entropy"
                icon={FaHandPaper}
                color="purple"
                variable="+ ENTROPY"
                effect="Maintains Human Necessity"
                strategies={[
                    { name: "Override Protocol", desc: "Layer 2 Logic: Critical decisions require biological key authorization." },
                    { name: "Creative Injection", desc: "Shift role focus to high-entropy tasks (Strategy, Empathy, Ethics)." },
                    { name: "Hybrid Workflows", desc: "Design systems where AI proposes, but Human disposes." }
                ]}
            />

            {/* LEVER 3: AUTONOMY (Hardware) */}
            <LeverCard 
                title="Invariant Containment"
                subtitle="Throttle Agent Autonomy"
                icon={FaMicrochip}
                color="red"
                variable="- AUTONOMY"
                effect="Limits Recursion Risk"
                strategies={[
                    { name: "Hardware Gating", desc: "Layer 0: Physical compute caps (FLOPS/Memory) to limit agent scale." },
                    { name: "Kill Switches", desc: "Hard-coded emergency stops that bypass software layers." },
                    { name: "Dual-Objective", desc: "Force agents to optimize for Safety > Performance." }
                ]}
            />

        </SimpleGrid>
    </Box>
  );
};