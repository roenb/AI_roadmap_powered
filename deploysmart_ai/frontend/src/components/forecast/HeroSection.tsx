import React from 'react';
import { Box, VStack, Heading, Text, Badge, Container } from '@chakra-ui/react';
import { motion } from 'framer-motion';
import { AtomicContent } from '../../data/StoryContentMatrix';

const MotionBox = motion(Box);

interface HeroProps {
  content?: AtomicContent['hero'];
}

export const HeroSection = ({ content }: HeroProps) => {
  const displayContent = content || {
      badge: "IAIso FORECAST PROTOCOL v5.0",
      title: "THE TRAJECTORY OF<br/>AUTOMATION",
      subtitle: "Mapping the inevitable shift from human labor to agentic workflows. Understand your position on the curve before the displacement event occurs."
  };

  return (
    <Box position="relative" overflow="hidden" py={20}>
      <Container maxW="container.lg" textAlign="center">
        <VStack spacing={6}>
          <Badge 
            colorScheme="cyan" 
            variant="outline" 
            px={3} 
            py={1} 
            borderRadius="full"
            letterSpacing="widest"
            fontSize="xs"
          >
            {displayContent.badge}
          </Badge>
          
          <Heading 
            as="h1" 
            size="4xl" 
            fontWeight="900" 
            letterSpacing="tighter"
            lineHeight="1.1"
            bgGradient="linear(to-r, white, gray.500)" 
            bgClip="text"
            dangerouslySetInnerHTML={{ __html: displayContent.title }}
          />
          
          <Text maxW="2xl" color="gray.400" fontSize="xl" lineHeight="1.8">
            {displayContent.subtitle}
          </Text>
        </VStack>
      </Container>
      
      {/* Background Glow Effect */}
      <Box 
        position="absolute" 
        top="50%" 
        left="50%" 
        transform="translate(-50%, -50%)" 
        w="600px" 
        h="600px" 
        bg="cyan.900" 
        filter="blur(120px)" 
        opacity={0.15} 
        zIndex={-1} 
      />
    </Box>
  );
};

export default HeroSection;