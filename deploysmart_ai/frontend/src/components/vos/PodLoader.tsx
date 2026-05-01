import React, { useEffect, useState } from 'react';
import { Box, VStack, Text, Progress, Heading } from '@chakra-ui/react';
import { motion } from 'framer-motion';

export const PodLoader = ({ onReady }: { onReady: () => void }) => {
  const [status, setStatus] = useState("Initializing Neural Handshake...");
  const [progress, setProgress] = useState(0);

  useEffect(() => {
    // Simulate the Pod Wake-up sequence
    // In reality, this component polls /api/pod/health until 200 OK
    const stages = [
        { p: 20, t: "Allocating Isolated Container..." },
        { p: 40, t: "Mounting User Context..." },
        { p: 60, t: "Hydrating Small Language Model..." },
        { p: 80, t: "Back Propagation Circuits: ON" },
        { p: 100, t: "Pod Active." }
    ];

    let currentStage = 0;
    const interval = setInterval(() => {
        if (currentStage >= stages.length) {
            clearInterval(interval);
            setTimeout(onReady, 500);
            return;
        }
        setProgress(stages[currentStage].p);
        setStatus(stages[currentStage].t);
        currentStage++;
    }, 800); // ~4 seconds total visual wait (masking the 2-5s backend boot)

    return () => clearInterval(interval);
  }, [onReady]);

  return (
    <Box h="100vh" bg="black" display="flex" alignItems="center" justifyContent="center">
        <VStack spacing={6} w="full" maxW="md">
            <Heading size="md" color="cyan.500" className="font-burst">DEPLOYING POD</Heading>
            <Progress value={progress} colorScheme="cyan" w="full" size="xs" hasStripe isAnimated />
            <Text color="gray.400" fontSize="xs" fontFamily="monospace">{status}</Text>
        </VStack>
    </Box>
  );
};