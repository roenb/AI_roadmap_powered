import React, { useState } from 'react';
import { 
  Box, HStack, VStack, Text, Icon, IconButton, Progress, Heading, 
  Divider, Modal, ModalOverlay, ModalContent, ModalBody, 
  ModalCloseButton, useDisclosure, Slider, SliderTrack, 
  SliderFilledTrack, SliderThumb 
} from '@chakra-ui/react';
import { HiOutlineCog, HiOutlineInformationCircle, HiChevronDoubleUp } from 'react-icons/hi';
import { FaShieldAlt, FaPowerOff, FaSearchPlus } from 'react-icons/fa';
import { motion } from 'framer-motion';
import { useTranslation } from 'next-i18next';

const MotionBox = motion(Box) as any;
const MotionIconButton = motion(IconButton) as any;

export const MobileSimulatorHull = ({ telemetry, onToggleL6, onToggleL0, l6Active, l0Active, density, onDensityChange }: any) => {
  const { t } = useTranslation('simulator');
  const { isOpen, onOpen, onClose } = useDisclosure();
  const isUnstable = telemetry.entropy > 75;

  return (
    <Box position="fixed" inset={0} pointerEvents="none" zIndex={10}>
      
      {/* 1. TOP HUD: MAGNIFIED INTELLIGENCE HUB */}
      <HStack justify="space-between" w="full" px={6} pt="100px" align="start">
        <VStack align="start" spacing={0}>
          <Text fontSize="9px" fontWeight="bold" letterSpacing="0.2em" color={isUnstable ? "red.400" : "cyan.400"}>
            {isUnstable ? "!! CRITICAL BREACH !!" : "SYSTEM NOMINAL"}
          </Text>
          <Heading size="xs" color="white" opacity={0.8}>ENTROPY: {telemetry.entropy}%</Heading>
        </VStack>
        
        <HStack spacing={4} pointerEvents="auto">
          {/* PULSING INFO BUTTON: Magnified for Mobile Access */}
          <MotionIconButton
            aria-label="System Info"
            icon={<HiOutlineInformationCircle />}
            variant="ghost"
            color="cyan.400"
            onClick={onOpen}
            fontSize="32px" // Magnified for touch
            animate={{ scale: [1, 1.15, 1], opacity: [0.7, 1, 0.7] }}
            transition={{ duration: 2, repeat: Infinity, ease: "easeInOut" }}
          />
          <MotionBox animate={{ rotate: 360 }} transition={{ duration: 10, repeat: Infinity, ease: "linear" }}>
            <Icon as={HiOutlineCog} boxSize={6} color="whiteAlpha.400" />
          </MotionBox>
        </HStack>
      </HStack>

      {/* 2. BOTTOM CONTROL LASH: Integrated Magnifier & Signals */}
      <Box position="absolute" bottom="30px" left="50%" transform="translateX(-50%)" w="94%" pointerEvents="auto">
        <VStack spacing={4} w="full">
          
          {/* DRAG INDICATOR: Signals that these controls have more depth */}
          <VStack spacing={0} opacity={0.6} onClick={onOpen} cursor="pointer">
            <Icon as={HiChevronDoubleUp} color="cyan.400" className="floating-chevron" />
            <Text fontSize="8px" fontWeight="bold" color="cyan.400" letterSpacing="widest">DRAG FOR DETAILS</Text>
          </VStack>

          <HStack w="full" p={3} bg="rgba(5, 10, 20, 0.9)" backdropFilter="blur(25px)" borderRadius="3xl" border="1px solid" borderColor={isUnstable ? "red.500" : "whiteAlpha.300"} justify="space-between" px={6}>
            
            {/* CLUSTER DENSITY MAGNIFIER (Set: Relevance_Weight) */}
            <VStack spacing={2} flex={1} maxW="30%">
              <Icon as={FaSearchPlus} color="cyan.400" boxSize={3} />
              <Slider min={0.5} max={3} step={0.1} value={density} onChange={onDensityChange} orientation="horizontal">
                <SliderTrack bg="whiteAlpha.200"><SliderFilledTrack bg="cyan.500"/></SliderTrack>
                <SliderThumb boxSize={3} bg="white" />
              </Slider>
              <Text fontSize="8px" fontWeight="bold" color="whiteAlpha.600">DENSITY</Text>
            </VStack>

            <Divider orientation="vertical" h="40px" mx={2} />

            {/* L6 SEGMENTATION */}
            <VStack spacing={1} onClick={onToggleL6} cursor="pointer">
              <IconButton aria-label="L6" icon={<FaShieldAlt />} colorScheme={l6Active ? "green" : "gray"} variant={l6Active ? "solid" : "ghost"} isRound size="lg" />
              <Text fontSize="8px" fontWeight="bold" color={l6Active ? "green.300" : "whiteAlpha.600"}>L6 SEG</Text>
            </VStack>

            {/* L0 KILL SWITCH */}
            <VStack spacing={1} onClick={onToggleL0} cursor="pointer">
              <IconButton 
                aria-label="L0" 
                icon={<FaPowerOff />} 
                colorScheme={l0Active ? "red" : "gray"} 
                variant={l0Active ? "solid" : "ghost"} 
                isRound size="lg"
                className={isUnstable && !l0Active ? "pulsating-red-glow" : ""} 
              />
              <Text fontSize="8px" fontWeight="bold" color={l0Active ? "red.300" : "whiteAlpha.600"}>L0 KILL</Text>
            </VStack>
          </HStack>
          
          <Progress value={telemetry.entropy} size="xs" w="90%" colorScheme={isUnstable ? "red" : "cyan"} bg="whiteAlpha.100" borderRadius="full" />
        </VStack>
      </Box>

      {/* 3. DETAILED CONTROL MODAL: Triggered by Info Pulse or Drag Indicator */}
      <Modal isOpen={isOpen} onClose={onClose} isCentered size="xs">
        <ModalOverlay backdropFilter="blur(15px)" />
        <ModalContent bg="rgba(5, 10, 20, 0.98)" border="1px solid" borderColor="cyan.500" borderRadius="3xl" color="white">
          <ModalBody py={10}>
            <VStack spacing={8} align="start">
              <Box>
                <Heading size="sm" color="cyan.400" mb={2}>SIMULATION LOGIC</Heading>
                <Text fontSize="sm" opacity={0.8}>{t('modal.engine_desc')}</Text>
              </Box>
              
              <VStack spacing={4} w="full">
                <Box p={4} bg="whiteAlpha.100" borderRadius="xl" borderLeft="4px solid" borderColor="green.400" w="full">
                   <HStack mb={2}><Icon as={FaShieldAlt} color="green.400"/><Text fontWeight="bold">L6 SEGMENTATION</Text></HStack>
                   <Text fontSize="xs" opacity={0.7}>{t('modal.l6_desc')}</Text>
                </Box>

                <Box p={4} bg="whiteAlpha.100" borderRadius="xl" borderLeft="4px solid" borderColor="red.400" w="full">
                   <HStack mb={2}><Icon as={FaPowerOff} color="red.400"/><Text fontWeight="bold">L0 KILL SWITCH</Text></HStack>
                   <Text fontSize="xs" opacity={0.7}>{t('modal.l0_desc')}</Text>
                </Box>
              </VStack>
            </VStack>
          </ModalBody>
        </ModalContent>
      </Modal>
    </Box>
  );
};