// src/components/landing/WhoWeAre.tsx

import React, { useState } from 'react';
import { 
  Box, Container, SimpleGrid, Heading, Text, VStack, Button, 
  Icon, HStack, Badge, useColorModeValue, IconButton, Link 
} from '@chakra-ui/react';
import { motion, AnimatePresence } from 'framer-motion';
import { FaGithub, FaShieldAlt, FaNetworkWired, FaUsers, FaLinkedin, FaEnvelope } from 'react-icons/fa';
import { useTranslation, Trans } from 'next-i18next';
import Image from 'next/image';
import { EntropyField } from './EntropyField';

// --- ANIMATION COMPONENTS ---
const MotionBox = motion(Box);
const MotionButton = motion(Button);

// --- REUSABLE PULSING TOGGLE ---
const PulsingToggle = ({ label, isActive, onClick }: { label: string, isActive: boolean, onClick: () => void }) => (
  <MotionButton
    onClick={onClick}
    variant="ghost"
    size="sm"
    rounded="full"
    px={6}
    py={4}
    color={isActive ? "white" : "gray.500"}
    bg={isActive ? "whiteAlpha.200" : "transparent"}
    _hover={{ bg: "whiteAlpha.300", color: "white" }}
    
    // PULSE ANIMATION IF INACTIVE
    animate={!isActive ? {
        opacity: [0.6, 1, 0.6],
        scale: [0.98, 1.02, 0.98],
        textShadow: [
            "0 0 0px rgba(255,255,255,0)", 
            "0 0 10px rgba(255,255,255,0.3)", 
            "0 0 0px rgba(255,255,255,0)"
        ]
    } : {
        opacity: 1,
        scale: 1,
        textShadow: "0 0 0px transparent"
    }}
    transition={{ duration: 3, repeat: Infinity, ease: "easeInOut" }}
  >
    <Text fontWeight="bold" letterSpacing="wide" fontSize="xs">
        {label}
    </Text>
  </MotionButton>
);

export const WhoWeAre = () => {
  const { t } = useTranslation('landing');
  
  // STATE FOR TOGGLE
  const [viewMode, setViewMode] = useState<'MISSION' | 'LEADERSHIP'>('MISSION');

  const gradientText = useColorModeValue(
    "linear(to-r, cyan.600, purple.600, pink.600)", 
    "linear(to-r, cyan.300, purple.400, pink.500)"
  );

  return (
    <Box as="section" py={{ base: 20, md: 32 }} position="relative" overflow="hidden" role="region" aria-label={t('who_we_are.section_label')}>
      
      {/* Background Decorative Elements */}
      <Box 
        position="absolute" top="10%" right="-5%" width="500px" height="500px" 
        bg="purple.900" opacity={0.2} filter="blur(120px)" borderRadius="full" zIndex={0} 
      />
      
      <Container maxW="container.xl" position="relative" zIndex={1}>
        <SimpleGrid columns={{ base: 1, lg: 2 }} spacing={{ base: 12, lg: 20 }} alignItems="center">
          
          {/* LEFT: CONTENT AREA */}
          <Box>
            
            {/* TOGGLE SWITCH */}
            <HStack bg="blackAlpha.400" p={1} borderRadius="full" border="1px solid" borderColor="whiteAlpha.200" w="fit-content" mb={8}>
                <PulsingToggle 
                    label="MISSION" 
                    isActive={viewMode === 'MISSION'} 
                    onClick={() => setViewMode('MISSION')} 
                />
                <PulsingToggle 
                    label="LEADERSHIP" 
                    isActive={viewMode === 'LEADERSHIP'} 
                    onClick={() => setViewMode('LEADERSHIP')} 
                />
            </HStack>

            <AnimatePresence mode='wait'>
                {viewMode === 'MISSION' ? (
                    <MotionBox 
                        key="mission"
                        initial={{ opacity: 0, x: -20 }} 
                        animate={{ opacity: 1, x: 0 }} 
                        exit={{ opacity: 0, x: 20 }}
                        transition={{ duration: 0.3 }}
                    >
                        <VStack align="start" spacing={8}>
                            <Box>
                            <HStack mb={4}>
                                <Badge colorScheme="cyan" variant="solid" px={3} py={1} borderRadius="full">
                                {t('who_we_are.section_label')}
                                </Badge>
                                <HStack color="cyan.400" fontSize="sm" fontWeight="bold">
                                <Icon as={FaShieldAlt} />
                                <Text>{t('who_we_are.section_sublabel')}</Text>
                                </HStack>
                            </HStack>
                            
                            <Heading as="h2" size="3xl" lineHeight="1.1" mb={6} bgGradient={gradientText} bgClip="text" letterSpacing="tight">
                                <Trans i18nKey="who_we_are.main_title" ns="landing">Architects of the <br /> Entropy Floor.</Trans>
                            </Heading>
                            
                            <Text fontSize="xl" color="gray.300" lineHeight="1.8">
                                {t('who_we_are.description')}
                            </Text>
                            </Box>

                            <SimpleGrid columns={{ base: 1, md: 2 }} spacing={6} w="full">
                            <Box p={5} bg="whiteAlpha.50" borderRadius="xl" border="1px solid" borderColor="whiteAlpha.100">
                                <Icon as={FaNetworkWired} color="pink.400" w={6} h={6} mb={3} aria-hidden="true" />
                                <Text fontWeight="bold" color="white" mb={1}>{t('who_we_are.feature_1.title')}</Text>
                                <Text fontSize="sm" color="gray.400">{t('who_we_are.feature_1.desc')}</Text>
                            </Box>
                            <Box p={5} bg="whiteAlpha.50" borderRadius="xl" border="1px solid" borderColor="whiteAlpha.100">
                                <Icon as={FaUsers} color="cyan.400" w={6} h={6} mb={3} aria-hidden="true" />
                                <Text fontWeight="bold" color="white" mb={1}>{t('who_we_are.feature_2.title')}</Text>
                                <Text fontSize="sm" color="gray.400">{t('who_we_are.feature_2.desc')}</Text>
                            </Box>
                            </SimpleGrid>

                            <Button 
                            as="a" href="https://github.com/SmartTasksOrg/deploysmart_ai" target="_blank" rel="noopener noreferrer"
                            size="lg" colorScheme="purple" variant="outline" rightIcon={<FaGithub />} _hover={{ bg: "whiteAlpha.200" }}
                            aria-label="View Manifesto on GitHub"
                            >
                            {t('who_we_are.cta_button')}
                            </Button>
                        </VStack>
                    </MotionBox>
                ) : (
                    <MotionBox 
                        key="leadership"
                        initial={{ opacity: 0, x: -20 }} 
                        animate={{ opacity: 1, x: 0 }} 
                        exit={{ opacity: 0, x: 20 }}
                        transition={{ duration: 0.3 }}
                    >
                        <VStack align="start" spacing={8}>
                            <Box borderLeft="4px solid" borderColor="brand.neonPink" pl={6} py={2}>
                            <Text fontSize="xl" fontStyle="italic" color="white" mb={2}>
                                "{t('who_we_are.founders.ceo_quote')}"
                            </Text>
                            <Text fontSize="sm" color="brand.neonPink" fontWeight="bold">
                                — SYSTEM CHECK
                            </Text>
                            </Box>

                            <SimpleGrid columns={1} spacing={6} w="full">
                            
                            {/* FOUNDER 1 */}
                            <HStack align="start" p={6} bg="whiteAlpha.50" borderRadius="xl" border="1px solid" borderColor="whiteAlpha.100" spacing={5}>
                                <Box flexShrink={0} borderRadius="lg" overflow="hidden" w="80px" h="80px" border="2px solid" borderColor="purple.500">
                                <Image src="/assets/avatars/roen.jpg" alt="Roen - CEO" width={80} height={80} style={{ objectFit: 'cover' }} />
                                </Box>
                                <Box flex={1}>
                                <HStack justify="space-between">
                                    <Text fontWeight="bold" color="white" fontSize="lg">{t('who_we_are.founders.roen.name')}</Text>
                                    
                                    {/* INCREASED LINKEDIN SIZE */}
                                    <Link href="https://www.linkedin.com/in/roen-branham-167ab29/" isExternal>
                                        <IconButton 
                                            aria-label="LinkedIn" 
                                            icon={<FaLinkedin fontSize="20px" />} 
                                            size="sm" 
                                            colorScheme="linkedin" 
                                            variant="ghost" 
                                        />
                                    </Link>
                                </HStack>
                                <Text fontSize="xs" color="purple.300" mb={2} letterSpacing="wide">{t('who_we_are.founders.roen.title').toUpperCase()}</Text>
                                <Text fontSize="sm" color="gray.400" lineHeight="1.6">{t('who_we_are.founders.roen.bio')}</Text>
                                </Box>
                            </HStack>

                            {/* FOUNDER 2 */}
                            <HStack align="start" p={6} bg="whiteAlpha.50" borderRadius="xl" border="1px solid" borderColor="whiteAlpha.100" spacing={5}>
                                <Box flexShrink={0} borderRadius="lg" overflow="hidden" w="80px" h="80px" border="2px solid" borderColor="cyan.500">
                                <Image src="/assets/avatars/le.jpg" alt="Le - CTO" width={80} height={80} style={{ objectFit: 'cover' }} />
                                </Box>
                                <Box flex={1}>
                                <HStack justify="space-between">
                                    <Text fontWeight="bold" color="white" fontSize="lg">{t('who_we_are.founders.le.name')}</Text>
                                    
                                    {/* INCREASED LINKEDIN SIZE */}
                                    <Link href="https://www.linkedin.com/in/lee-thanh-76aa8ba0/" isExternal>
                                        <IconButton 
                                            aria-label="LinkedIn" 
                                            icon={<FaLinkedin fontSize="20px" />} 
                                            size="sm" 
                                            colorScheme="linkedin" 
                                            variant="ghost" 
                                        />
                                    </Link>
                                </HStack>
                                <Text fontSize="xs" color="cyan.300" mb={2} letterSpacing="wide">{t('who_we_are.founders.le.title').toUpperCase()}</Text>
                                <Text fontSize="sm" color="gray.400" lineHeight="1.6">{t('who_we_are.founders.le.bio')}</Text>
                                </Box>
                            </HStack>

                            </SimpleGrid>

                            {/* NEW CONTACT BUTTON */}
                            <Button 
                                as="a" 
                                href="/contact" 
                                size="lg" 
                                w="full"
                                colorScheme="cyan" 
                                variant="outline" 
                                rightIcon={<FaEnvelope />} 
                                _hover={{ bg: "whiteAlpha.200" }}
                            >
                                {t('who_we_are.contact_button', 'Get in Touch')}
                            </Button>

                        </VStack>
                    </MotionBox>
                )}
            </AnimatePresence>
          </Box>

          {/* RIGHT: Visual Animation */}
          <MotionBox 
            position="relative"
            initial={{ opacity: 0, x: 50 }}
            whileInView={{ opacity: 1, x: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.8 }}
            h={{ base: "400px", lg: "600px" }}
          >
            <Box 
              position="relative" w="full" h="full"
              borderRadius="2xl" overflow="hidden" 
              boxShadow="0 0 40px rgba(0,0,0,0.5)"
              border="1px solid" borderColor="whiteAlpha.200"
              bg="rgba(0,0,0,0.4)"
            >
              <EntropyField />
              <Box position="absolute" bottom={8} left={8} zIndex={3} pointerEvents="none">
                <Text fontSize="xs" fontWeight="bold" color="cyan.300" letterSpacing="widest" mb={1}>
                  {t('who_we_are.visual_overlay.label')}
                </Text>
                <Heading size="md" color="white">{t('who_we_are.visual_overlay.title')}</Heading>
                <HStack mt={2} spacing={4}>
                  <Badge colorScheme="green" variant="solid" bg="green.500" color="white">{t('who_we_are.visual_overlay.status')}</Badge>
                  <Text fontSize="xs" color="gray.300">{t('who_we_are.visual_overlay.latency')}</Text>
                </HStack>
              </Box>
            </Box>
            <Box position="absolute" top="-20px" right="-20px" w="full" h="full" border="1px solid" borderColor="pink.500" opacity={0.3} borderRadius="2xl" zIndex={-1} />
          </MotionBox>

        </SimpleGrid>
      </Container>
    </Box>
  );
};