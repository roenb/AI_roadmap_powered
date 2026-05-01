import React, { useState } from 'react';
import { Box, VStack, Button, Text, Heading, Code, Spinner, useToast } from '@chakra-ui/react';
import { FaBolt, FaTerminal } from 'react-icons/fa';
import { PodLoader } from '../vos/PodLoader';

export const LiveCoachSession = ({ role }: { role: string }) => {
  const [status, setStatus] = useState<'idle' | 'booting' | 'active'>('idle');
  const [insight, setInsight] = useState<any>(null);
  const toast = useToast();

  const launchPod = async () => {
    setStatus('booting');
    // 1. Trigger Gateway to Spawn Pod
    try {
        // Simulate API call to Gateway
        // const res = await fetch('/api/gateway/pod/forecast', ...)
        
        // For Demo/Dev Mode, we simulate the wait then success
        setTimeout(async () => {
            // Mock Data returned from Pod
            const mockResponse = {
                role: role,
                risk_score: 78,
                narrative: `As a ${role}, your vectors intersect with Q3 2026 Agentic Capabilities.`,
                magnified_insight: "[MAGNIFIED] Back-propagating from 2027: Shift to 'Orchestration'. Risk reduced to 46%."
            };
            setInsight(mockResponse);
            setStatus('active');
        }, 4000); // 4s boot simulation

    } catch (e) {
        toast({ title: "Pod Launch Failed", status: "error" });
        setStatus('idle');
    }
  };

  if (status === 'booting') return <PodLoader onReady={() => {}} />;

  if (status === 'active' && insight) {
      return (
        <Box bg="black" p={8} border="1px solid" borderColor="cyan.500" borderRadius="xl">
            <VStack align="start" spacing={6}>
                <Heading size="md" color="cyan.400" className="font-burst">LIVE POD SESSION_01</Heading>
                <Text color="gray.300">{insight.narrative}</Text>
                
                <Box bg="gray.900" p={4} borderRadius="md" w="full" borderLeft="4px solid" borderColor="purple.500">
                    <Text fontSize="xs" color="purple.300" mb={2}>BACK PROPAGATION ENGINE [ACTIVE]</Text>
                    <Text color="white" fontFamily="monospace">{insight.magnified_insight}</Text>
                </Box>
                
                <Button variant="outline" colorScheme="red" size="sm" onClick={() => setStatus('idle')}>
                    TERMINATE SESSION
                </Button>
            </VStack>
        </Box>
      );
  }

  return (
    <Box textAlign="center" py={10}>
        <Button 
            size="lg" 
            colorScheme="cyan" 
            leftIcon={<FaBolt />} 
            onClick={launchPod}
            className="font-burst"
            _hover={{ transform: "scale(1.05)", boxShadow: "0 0 20px cyan" }}
        >
            LAUNCH LIVE COACHING POD
        </Button>
        <Text mt={4} color="gray.500" fontSize="sm">
            Spawns a dedicated AI container (DevMode: Local). <br/>
            Wait time: ~10 seconds.
        </Text>
    </Box>
  );
};