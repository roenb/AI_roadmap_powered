import React from "react";
import { Box, Text, VStack, Circle, Center, HStack, Heading } from "@chakra-ui/react";

interface BoardwalkVisualizerProps {
  sectionId: string | number;
}

const BoardwalkVisualizer = ({ sectionId }: BoardwalkVisualizerProps) => {
  return (
    <Box 
      position="relative" 
      w="full" 
      h="full" 
      minH="500px" 
      className="vos-glass"
      overflow="hidden"
      borderRadius="4xl"
    >
      <Box 
        position="absolute" 
        inset={0} 
        backgroundImage="radial-gradient(circle, rgba(255,255,255,0.1) 1px, transparent 1px)" 
        backgroundSize="60px 60px" 
        pointerEvents="none"
      />
      
      <Center h="full">
        <VStack spacing={8} zIndex={1}>
          <Box position="relative">
            <Circle 
              size="240px" 
              border="3px solid" 
              borderColor="brand.neonPink" 
              boxShadow="0 0 40px rgba(255, 90, 95, 0.5)"
            />
            <Circle 
              size="180px" 
              position="absolute" 
              top="30px" 
              left="30px" 
              border="3px solid" 
              borderColor="brand.electricBlue" 
              boxShadow="0 0 30px rgba(74, 144, 226, 0.4)"
            />
            <Center position="absolute" inset={0}>
              <Circle size="24px" bg="white" boxShadow="0 0 20px #FFFFFF" />
            </Center>
          </Box>

          <VStack spacing={2}>
            <Text color="white" fontSize="xs" fontWeight="900" letterSpacing="0.5em">
              INVARIANT MAGNIFICATION
            </Text>
            <Heading color="white" fontSize="5xl" fontWeight="900" letterSpacing="-0.05em">
              STAGE_{sectionId}
            </Heading>
          </VStack>
        </VStack>
      </Center>
    </Box>
  );
};

export default BoardwalkVisualizer;