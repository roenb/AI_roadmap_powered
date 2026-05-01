import React from 'react';
import { Box, Heading, Text, SimpleGrid, Icon, Container } from '@chakra-ui/react';
import { motion } from 'framer-motion';
import PublicHeader from '../../components/Layout/PublicHeader';
import Footer from '../../components/Layout/Footer';
import { FaRocket, FaShieldAlt, FaCodeBranch } from 'react-icons/fa';

// [FIX] Standard Framer Motion syntax
const MotionBox = motion(Box);

export default function RoadmapHistory() {
  const milestones = [
    { title: 'Phase 1: Foundation', desc: 'Core logic & Authentication', icon: FaRocket },
    { title: 'Phase 2: Security', desc: 'Sovereign Data Controls', icon: FaShieldAlt },
    { title: 'Phase 3: Scale', desc: 'Enterprise Data Fabric', icon: FaCodeBranch },
  ];

  return (
    <Box bg="black" minH="100vh" display="flex" flexDirection="column">
      <PublicHeader />
      <Container maxW="container.xl" flex="1" pt={16} pb={24}>
        <Heading mb={4} bgGradient="linear(to-r, cyan.400, purple.500)" bgClip="text" size="2xl">
          System Roadmap History
        </Heading>
        <Text color="gray.400" mb={12} fontSize="xl">
          Evolutionary milestones of the DeploySmart architecture.
        </Text>
        
        <SimpleGrid columns={[1, 2, 3]} spacing={8}>
           {milestones.map((item, index) => (
             <MotionBox 
                key={index}
                whileHover={{ scale: 1.03 }}
                p={8} 
                bg="whiteAlpha.100"
                border="1px solid"
                borderColor="whiteAlpha.200"
                borderRadius="xl"
                transition="all 0.3s ease"
                _hover={{ borderColor: "cyan.500", boxShadow: "0 0 20px rgba(0, 255, 255, 0.1)" }}
             >
                <Icon as={item.icon} w={10} h={10} color="cyan.400" mb={6} />
                <Heading size="md" color="white" mb={3}>{item.title}</Heading>
                <Text fontSize="md" color="gray.300">{item.desc}</Text>
             </MotionBox>
           ))}
        </SimpleGrid>
      </Container>
      <Footer />
    </Box>
  );
}