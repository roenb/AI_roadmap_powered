import React, { useState, useEffect, useRef } from 'react';
import { 
  Box, VStack, Text, Button, Input, Badge, useToast, HStack 
} from '@chakra-ui/react';
import { motion } from 'framer-motion';
import { useVOS } from './VOSEngine'; 
import { AtomicContent } from '../../data/StoryContentMatrix';

const MotionBox = motion(Box);

interface HudProps {
    autoStartRole?: string;
    content?: AtomicContent['hud'];
}

export const LegacyRoadmapHud = ({ autoStartRole, content }: HudProps) => {
  const [role, setRole] = useState('');
  const [isProcessing, setIsProcessing] = useState(false);
  const [result, setResult] = useState<any>(null);
  const toast = useToast();
  const hasAutoStarted = useRef(false);
  
  const ENABLE_GUEST_ACCESS = process.env.NEXT_PUBLIC_ENABLE_GUEST_ACCESS === 'true';
  
  const vos = useVOS();
  const setParticleColor = vos?.setParticleColor ?? ((c: string) => {});
  const triggerShockwave = vos?.triggerShockwave ?? (() => {});

  const displayContent = content || {
      badge: "JOB_ROADMAP_GENERATOR_V5",
      placeholder: "e.g. Graphic Designer, Data Analyst...",
      button: "INITIATE ANALYSIS"
  };

  // --- AUTO START LOGIC ---
  useEffect(() => {
      if (autoStartRole && !hasAutoStarted.current && !result) {
          setRole(autoStartRole);
          hasAutoStarted.current = true;
          setTimeout(() => {
              handleAction(autoStartRole);
          }, 800);
      }
  }, [autoStartRole]);

  const handleAction = async (overrideRole?: string) => {
    const activeRole = overrideRole || role;
    if (!activeRole) {
        toast({ title: "Role required", status: "warning" });
        return;
    }

    setIsProcessing(true);
    setParticleColor('#F6AD55'); 

    if (ENABLE_GUEST_ACCESS) {
        await executeDirectAnalysis(activeRole);
    } else {
        await executeLotteryRegistration(activeRole);
    }
  };

  const executeLotteryRegistration = async (targetRole: string) => {
    setTimeout(() => {
        setIsProcessing(false);
        setParticleColor('#805AD5'); 
        setResult({ 
            analysis: { 
                displacement_risk: "PENDING (LOTTERY)", 
                transformation_year: "WAITLISTED", 
                magnification_notes: "You have been entered into the priority queue for AI Pod assignment." 
            } 
        });
        triggerShockwave();
        toast({
            title: "Roadmap Request Queued",
            description: `Role '${targetRole}' entered into Readiness Lottery.`,
            status: "info",
            duration: 6000,
            isClosable: true,
            position: "top"
        });
    }, 2000);
  };

  const executeDirectAnalysis = async (targetRole: string) => {
    try {
        const API_URL = 'http://localhost:8011';
        const res = await fetch(`${API_URL}/api/v1/readiness/analyze`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ role: targetRole })
        });
        if (!res.ok) throw new Error("Analysis Failed");
        const data = await res.json();
        await new Promise(r => setTimeout(r, 1000)); 
        setResult(data);
        triggerShockwave();
        setParticleColor('#48BB78'); 
    } catch (e: any) {
        console.error(e);
        setParticleColor('#F56565'); 
        toast({ title: "Analysis Error", description: e.message, status: "error" });
    } finally {
        setIsProcessing(false);
    }
  };

  return (
    <MotionBox
      initial={{ opacity: 0, scale: 0.9 }}
      animate={{ opacity: 1, scale: 1 }}
      bg="rgba(10, 10, 15, 0.85)" 
      backdropFilter="blur(12px)"
      border="1px solid rgba(0, 255, 255, 0.2)"
      borderRadius="xl"
      p={8}
      maxW="550px"
      mx="auto"
      boxShadow="0 0 40px rgba(0,0,0,0.6)"
    >
      <VStack spacing={6} align="stretch">
        <HStack justify="space-between">
            <Text color="cyan.400" fontFamily="mono" fontSize="sm">/// {displayContent.badge}</Text>
            <Badge colorScheme="purple" variant="solid" boxShadow="0 0 10px purple">
                BACK-PROP: ACTIVE
            </Badge>
        </HStack>
        
        {!result ? (
            <>
                <Text color="whiteAlpha.800" fontSize="md">
                    {ENABLE_GUEST_ACCESS ? "DEV MODE: Direct Access." : "High demand. Enter role to join waiting list."}
                </Text>
                <Input 
                    placeholder={displayContent.placeholder} 
                    color="white" 
                    borderColor="whiteAlpha.300" 
                    value={role} 
                    onChange={(e) => setRole(e.target.value)} 
                    size="lg" 
                />
                <Button 
                    w="full" 
                    colorScheme={ENABLE_GUEST_ACCESS ? "cyan" : "purple"} 
                    variant={ENABLE_GUEST_ACCESS ? "outline" : "solid"} 
                    isLoading={isProcessing} 
                    loadingText="PROCESSING..." 
                    onClick={() => handleAction()} 
                    h="50px"
                >
                    {displayContent.button}
                </Button>
            </>
        ) : (
            <VStack spacing={4} align="start" animation="fadeIn 0.5s">
                <Text color="gray.400" fontSize="sm">ANALYSIS COMPLETE</Text>
                <HStack w="full" justify="space-between"><Text color="white">Displacement Risk:</Text><Text color="red.300" fontWeight="bold">{result.analysis.displacement_risk}</Text></HStack>
                <HStack w="full" justify="space-between"><Text color="white">Transformation Year:</Text><Text color="cyan.300" fontWeight="bold">{result.analysis.transformation_year}</Text></HStack>
                <Text fontSize="xs" color="purple.300" fontFamily="mono">NOTES: {result.analysis.magnification_notes}</Text>
                <Button w="full" size="sm" onClick={() => { setResult(null); hasAutoStarted.current = false; }}>RESET VECTOR</Button>
            </VStack>
        )}
      </VStack>
    </MotionBox>
  );
};

export default LegacyRoadmapHud;