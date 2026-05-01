import React, { useState, useEffect } from 'react';
import {
  Box, VStack, Text, Button, Checkbox, Tabs, TabList, TabPanels, Tab, TabPanel, 
  Heading, Badge, useToast, Icon, HStack, Divider
} from '@chakra-ui/react';
import { motion, AnimatePresence } from 'framer-motion';
import { FaLinkedin, FaCloudUploadAlt, FaUserSecret, FaGlobe, FaExclamationTriangle, FaMagic } from 'react-icons/fa';

const MotionBox = motion(Box);
const EU_ZONES = ['DE', 'FR', 'IT', 'ES', 'PL', 'NL', 'BE', 'SE', 'CH', 'AT', 'DK', 'FI', 'IE', 'NO', 'PT'];

interface AuthData {
  role: string;
  industry: string;
  authType: string;
}

export const AuthOverlay = ({ onComplete }: { onComplete: (data: AuthData) => void }) => {
  const [step, setStep] = useState<'gdpr' | 'method' | 'processing'>('gdpr');
  const [region, setRegion] = useState('US');
  const [consent, setConsent] = useState({ data: false, ai: false });
  const [isLoading, setIsLoading] = useState(false);
  const [missingEnv, setMissingEnv] = useState(false);
  const toast = useToast();

  useEffect(() => {
    const offset = new Date().getTimezoneOffset();
    if (offset <= 60 && offset >= -180) setRegion('DE'); 
    else setRegion('US');

    // Check Env on Mount
    if (!process.env.NEXT_PUBLIC_LINKEDIN_CLIENT_ID) {
        console.warn("Dev Mode: NEXT_PUBLIC_LINKEDIN_CLIENT_ID is missing.");
        setMissingEnv(true);
    }
  }, []);

  const isEU = EU_ZONES.includes(region);

  const handleConsent = () => {
    if (!consent.data || !consent.ai) {
      toast({ title: "Protocol Violation", description: "Consent required.", status: "error" });
      return;
    }
    setStep('method');
  };

  const handleLinkedInConnect = () => {
    setIsLoading(true);
    
    // 1. DIRECT CHECK: Ignore state race conditions, check the env directly
    const envMissing = !process.env.NEXT_PUBLIC_LINKEDIN_CLIENT_ID;

    if (envMissing || missingEnv) {
        console.log("Entering Simulation Mode...");
        setTimeout(() => {
            toast({ 
                title: "Simulation Mode Active", 
                description: "Bypassed OAuth. Generating Synthetic User Vector...", 
                status: "info", 
                icon: <FaMagic />,
                duration: 3000
            });
            
            // Complete the flow with synthetic data
            onComplete({
                role: "Simulated Engineer",
                industry: "Artificial Intelligence",
                authType: "linkedin_sim"
            });
            setIsLoading(false);
        }, 1500);
        return;
    }

    // 2. REAL MODE
    const clientId = process.env.NEXT_PUBLIC_LINKEDIN_CLIENT_ID;
    const redirectUri = encodeURIComponent(process.env.NEXT_PUBLIC_LINKEDIN_REDIRECT_URI || "");
    window.location.href = `https://www.linkedin.com/oauth/v2/authorization?response_type=code&client_id=${clientId}&redirect_uri=${redirectUri}&scope=openid%20profile%20email`;
  };

  const handleGuestAccess = () => {
      onComplete({
          role: "Guest User",
          industry: "General",
          authType: "guest"
      });
  };

  return (
    <AnimatePresence>
        <MotionBox
          initial={{ opacity: 0 }} animate={{ opacity: 1 }}
          position="fixed" top={0} left={0} right={0} bottom={0}
          zIndex={9999}
          bg="rgba(2, 4, 8, 0.98)" backdropFilter="blur(20px)"
          display="flex" alignItems="center" justifyContent="center"
        >
          <MotionBox 
            bg="#050A14" 
            p={10} 
            borderRadius="2xl" 
            border="1px solid"
            borderColor="cyan.900"
            boxShadow="0 0 80px rgba(0, 200, 255, 0.05)"
            maxW="550px" 
            w="90%"
          >
            {/* HEADER */}
            <HStack justify="space-between" mb={8}>
                <Badge colorScheme="cyan" variant="outline" px={2} py={1} letterSpacing="widest">IAIso FRAMEWORK v5.0</Badge>
                <HStack color="gray.500" fontSize="xs">
                    <Icon as={FaGlobe} />
                    <Text>REGION: {region} {isEU ? "(GDPR ZONE)" : "(GLOBAL)"}</Text>
                </HStack>
            </HStack>

            {step === 'gdpr' && (
                <VStack spacing={8} align="stretch">
                    <Box>
                        <Heading size="lg" color="white" mb={2} className="font-burst">Protocol Initialization</Heading>
                        <Text color="gray.400" fontSize="sm">
                            To initialize the physics engine, we require access to your localized professional data. 
                        </Text>
                    </Box>
                    <VStack align="start" spacing={5}>
                        <Checkbox isChecked={consent.data} onChange={(e) => setConsent({...consent, data: e.target.checked})} colorScheme="cyan">
                            <Text color="white" fontSize="sm" fontWeight="bold">Authorize Data Ingestion</Text>
                        </Checkbox>
                        <Checkbox isChecked={consent.ai} onChange={(e) => setConsent({...consent, ai: e.target.checked})} colorScheme="cyan">
                            <Text color="white" fontSize="sm" fontWeight="bold">Accept Obsolescence Risk</Text>
                        </Checkbox>
                    </VStack>
                    <Button w="full" h="50px" colorScheme="cyan" onClick={handleConsent} isDisabled={!consent.data || !consent.ai}>
                        INITIALIZE UPLINK
                    </Button>
                </VStack>
            )}

            {step === 'method' && (
                <VStack spacing={6} align="stretch">
                     <Box mb={4}>
                        <Heading size="lg" color="white" mb={2}>Identify Vector</Heading>
                        <Text color="gray.400" fontSize="sm">How should we construct your digital twin?</Text>
                    </Box>

                    <Tabs isFitted variant="enclosed" defaultIndex={isEU ? 0 : 1}>
                        <TabList mb="1em">
                            <Tab _selected={{ color: 'cyan.400', borderColor: 'cyan.400', bg: 'whiteAlpha.50' }}>Connect</Tab>
                            <Tab _selected={{ color: 'cyan.400', borderColor: 'cyan.400', bg: 'whiteAlpha.50' }}>Upload</Tab>
                        </TabList>
                        <TabPanels>
                            <TabPanel px={0}>
                                <VStack spacing={4}>
                                    <Button 
                                        w="full" h="56px" colorScheme="linkedin" leftIcon={missingEnv ? <FaMagic /> : <FaLinkedin />} 
                                        onClick={handleLinkedInConnect} 
                                        isLoading={isLoading}
                                        loadingText="SIMULATING HANDSHAKE..."
                                    >
                                        {missingEnv ? "SIMULATE CONNECTION (DEV)" : "AUTO-IMPORT VIA LINKEDIN"}
                                    </Button>
                                    {missingEnv && (
                                        <HStack color="orange.400" bg="orange.900" p={2} borderRadius="md" fontSize="xs" w="full" justify="center">
                                            <Icon as={FaExclamationTriangle} />
                                            <Text>Dev Mode: Keys Missing. Simulation Active.</Text>
                                        </HStack>
                                    )}
                                </VStack>
                            </TabPanel>
                            <TabPanel px={0}>
                                <VStack spacing={4}>
                                    <Button w="full" h="56px" variant="outline" colorScheme="cyan" leftIcon={<FaCloudUploadAlt />} onClick={() => toast({ title: "Coming Soon", status: "info" })}>
                                        UPLOAD DATA ARCHIVE
                                    </Button>
                                    <Button w="full" h="50px" variant="ghost" color="gray.400" leftIcon={<FaUserSecret />} onClick={handleGuestAccess}>
                                        CONTINUE AS GUEST
                                    </Button>
                                </VStack>
                            </TabPanel>
                        </TabPanels>
                    </Tabs>
                </VStack>
            )}
          </MotionBox>
        </MotionBox>
    </AnimatePresence>
  );
};