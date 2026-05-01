import React from 'react';
import { 
  Box, 
  Heading, 
  Text, 
  VStack, 
  Button, 
  Stat, 
  StatLabel, 
  StatNumber, 
  StatHelpText,
  SimpleGrid,
  Icon
} from '@chakra-ui/react';
import { motion } from 'framer-motion';
import { MdTimeline, MdTrackChanges, MdSpeed } from 'react-icons/md';

interface RealTimeSectionProps {
  onProceed: () => void;
  data?: {
    displacement: number;
    automation: number;
    velocity: string;
  };
}

/**
 * RealTimeSection: The Invariant Prognosis Node
 * Logic: Displays the '80/20' rule in a high-attention immersive frame.
 */
export const RealTimeSection: React.FC<RealTimeSectionProps> = ({ 
  onProceed, 
  data = { displacement: 49.999, automation: 80, velocity: 'High' } 
}) => {
  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.9, z: -100 }}
      animate={{ opacity: 1, scale: 1, z: 0 }}
      transition={{ duration: 1.2, ease: [0.16, 1, 0.3, 1] }}
    >
      <Box 
        className="vos-glass" 
        p={{ base: 10, md: 16 }} 
        position="relative"
        maxW="1000px"
        mx="auto"
      >
        <VStack spacing={12}>
          <Box textAlign="center">
            <Heading 
              size="sm" 
              color="brand.electricBlue" 
              letterSpacing="0.6em" 
              mb={8}
              textTransform="uppercase"
            >
              Invariant Detection: Active
            </Heading>
            
            <Text 
              fontSize={{ base: "7xl", md: "9xl" }} 
              fontWeight="900" 
              color="brand.neonPink" 
              lineHeight="1"
              // Mystic Tail Glow distribution
              textShadow="0 0 30px rgba(255, 0, 122, 0.5), 0 0 100px rgba(255, 0, 122, 0.1)"
            >
              {data.displacement}%
            </Text>
            <Text fontSize="2xl" fontWeight="bold" mt={4}>
              Resource Displacement Factor (RDF)
            </Text>
          </Box>

          <SimpleGrid columns={{ base: 1, md: 3 }} spacing={10} w="100%">
            <Stat p={6} bg="whiteAlpha.50" borderRadius="2xl" border="1px solid rgba(0, 240, 255, 0.2)">
              <StatLabel color="brand.electricBlue"><Icon as={MdSpeed} mr={2}/>Automation</StatLabel>
              <StatNumber fontSize="4xl">{data.automation}%</StatNumber>
              <StatHelpText>Systemic Load</StatHelpText>
            </Stat>

            <Stat p={6} bg="whiteAlpha.50" borderRadius="2xl" border="1px solid rgba(255, 0, 122, 0.2)">
              <StatLabel color="brand.neonPink"><Icon as={MdTrackChanges} mr={2}/>Divergence</StatLabel>
              <StatNumber fontSize="4xl">Critical</StatNumber>
              <StatHelpText>80/20 Threshold</StatHelpText>
            </Stat>

            <Stat p={6} bg="whiteAlpha.50" borderRadius="2xl" border="1px solid rgba(0, 240, 255, 0.2)">
              <StatLabel color="brand.electricBlue"><Icon as={MdTimeline} mr={2}/>Velocity</StatLabel>
              <StatNumber fontSize="4xl">{data.velocity}</StatNumber>
              <StatHelpText>Trend Analysis</StatHelpText>
            </Stat>
          </SimpleGrid>

          <VStack spacing={6}>
            <Text fontSize="lg" textAlign="center" maxW="700px" color="whiteAlpha.800">
              Your organizational reality is currently "Doping." The productivity win is being stripped 
              by a collapse in the human labor contract. deploysmart_ai is now initializing invariant checks.
            </Text>
            
            {/* Power Law Button Dynamics applied here */}
            <Button variant="glow" onClick={onProceed}>
              Initialize Governance Engine
            </Button>
          </VStack>
        </VStack>
      </Box>
    </motion.div>
  );
};

export default RealTimeSection;